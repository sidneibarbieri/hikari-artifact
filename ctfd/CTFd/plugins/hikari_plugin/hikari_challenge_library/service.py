# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""Validate and import a reusable Hikari challenge package."""

import io
import json
from pathlib import PurePosixPath
from typing import Dict, Iterable, Mapping
from zipfile import BadZipFile, ZipFile

from flask_babel import gettext
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from CTFd.models import Flags, Hints, Tags, db
from CTFd.plugins.hikari_plugin import hikari_models
from CTFd.plugins.hikari_plugin.hikari_competitions.models import CompetitionRun
from CTFd.utils import get_app_config
from CTFd.utils.uploads.uploaders import FilesystemUploader, S3Uploader

from CTFd.plugins.hikari_plugin.hikari_lessons.models import ChallengeLesson

from .dto import ChallengeLibraryManifest, LibraryChallenge
from .models import ChallengeLibraryEntry, ChallengeLibraryImport


MAX_PACKAGE_BYTES = 512 * 1024 * 1024
MANIFEST_NAME = "manifest.json"


class ChallengeLibraryError(ValueError):
    """A package failed preflight validation or cannot be imported now."""


def import_library(file_obj: object, imported_by_user_id: int) -> ChallengeLibraryImport:
    """Create Hikari challenges only after the entire ZIP passes preflight."""
    package = _read_package(file_obj)
    _ensure_import_is_allowed(package.manifest)
    return _persist_library(package, imported_by_user_id)


class _ValidatedPackage:
    """Manifest and decoded log streams validated before database writes."""

    def __init__(
        self,
        manifest: ChallengeLibraryManifest,
        log_payloads: Mapping[str, bytes],
    ) -> None:
        self.manifest = manifest
        self.log_payloads = log_payloads


def _read_package(file_obj: object) -> _ValidatedPackage:
    if file_obj is None or not getattr(file_obj, "filename", ""):
        raise ChallengeLibraryError(gettext("Select a library ZIP file"))
    try:
        archive = ZipFile(file_obj)
    except BadZipFile as error:
        raise ChallengeLibraryError(gettext("The uploaded file is not a valid ZIP")) from error

    with archive:
        _validate_archive_members(archive)
        manifest = _read_manifest(archive)
        _validate_challenge_graph(manifest.challenges)
        log_payloads = _read_log_payloads(archive, manifest.challenges)
    return _ValidatedPackage(manifest, log_payloads)


def _validate_archive_members(archive: ZipFile) -> None:
    if sum(member.file_size for member in archive.infolist()) > MAX_PACKAGE_BYTES:
        raise ChallengeLibraryError(gettext("The library exceeds the 512 MB uncompressed limit"))
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        if path.is_absolute() or ".." in path.parts:
            raise ChallengeLibraryError(gettext("The library contains an invalid file path"))


def _read_manifest(archive: ZipFile) -> ChallengeLibraryManifest:
    try:
        raw_manifest = archive.read(MANIFEST_NAME)
    except KeyError as error:
        raise ChallengeLibraryError(gettext("The library must contain manifest.json.")) from error
    try:
        payload = json.loads(raw_manifest)
        return ChallengeLibraryManifest.parse_obj(payload)
    except (json.JSONDecodeError, ValidationError) as error:
        raise ChallengeLibraryError(gettext("Invalid manifest: %(erro)s", erro=error)) from error


def _validate_challenge_graph(challenges: Iterable[LibraryChallenge]) -> None:
    challenge_list = list(challenges)
    keys = [challenge.key for challenge in challenge_list]
    if len(keys) != len(set(keys)):
        raise ChallengeLibraryError(gettext("Each challenge needs a unique key"))
    known_keys = set(keys)
    for challenge in challenge_list:
        prerequisites = set(challenge.prerequisites)
        if challenge.key in prerequisites:
            raise ChallengeLibraryError(
                gettext("Challenge %(desafio)s cannot depend on itself", desafio=challenge.key)
            )
        unknown = prerequisites - known_keys
        if unknown:
            raise ChallengeLibraryError(
                gettext("Challenge %(desafio)s refers to missing dependencies: %(faltam)s",
                        desafio=challenge.key, faltam=", ".join(sorted(unknown)))
            )
    _reject_dependency_cycles(challenge_list)


def _reject_dependency_cycles(challenges: Iterable[LibraryChallenge]) -> None:
    prerequisites_by_key = {
        challenge.key: set(challenge.prerequisites) for challenge in challenges
    }
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(challenge_key: str) -> None:
        if challenge_key in visiting:
            raise ChallengeLibraryError(
                gettext("The library has a dependency cycle at %(desafio)s", desafio=challenge_key)
            )
        if challenge_key in visited:
            return
        visiting.add(challenge_key)
        for prerequisite_key in prerequisites_by_key[challenge_key]:
            visit(prerequisite_key)
        visiting.remove(challenge_key)
        visited.add(challenge_key)

    for challenge_key in prerequisites_by_key:
        visit(challenge_key)


def _read_log_payloads(
    archive: ZipFile,
    challenges: Iterable[LibraryChallenge],
) -> Dict[str, bytes]:
    payloads: Dict[str, bytes] = {}
    for challenge in challenges:
        if challenge.log_file is None:
            continue
        _validate_log_path(challenge.log_file)
        try:
            raw_log = archive.read(challenge.log_file)
        except KeyError as error:
            raise ChallengeLibraryError(
                gettext("Challenge %(desafio)s refers to %(arquivo)s, but the file is missing",
                        desafio=challenge.key, arquivo=challenge.log_file)
            ) from error
        try:
            records = json.loads(raw_log)
        except json.JSONDecodeError as error:
            raise ChallengeLibraryError(
                gettext("The log file of %(desafio)s is not valid JSON", desafio=challenge.key)
            ) from error
        if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
            raise ChallengeLibraryError(
                gettext("The log file of %(desafio)s must be a JSON list of objects",
                        desafio=challenge.key)
            )
        payloads[challenge.key] = raw_log
    return payloads


def _validate_log_path(log_file: str) -> None:
    path = PurePosixPath(log_file)
    if path.is_absolute() or ".." in path.parts or path.parts[:1] != ("logs",):
        raise ChallengeLibraryError(gettext("Log files must be in the logs/ directory"))
    if path.suffix.lower() != ".json":
        raise ChallengeLibraryError(gettext("Log files must use the .json extension"))


def _ensure_import_is_allowed(manifest: ChallengeLibraryManifest) -> None:
    if CompetitionRun.query.filter(
        CompetitionRun.status.in_({"scheduled", "running", "paused"})
    ).first():
        raise ChallengeLibraryError(
            gettext("Do not import challenges while a run is scheduled or active")
        )
    if ChallengeLibraryImport.query.filter_by(package_key=manifest.package_key).first():
        raise ChallengeLibraryError(gettext("This library was already imported on this installation"))


def _persist_library(
    package: _ValidatedPackage,
    imported_by_user_id: int,
) -> ChallengeLibraryImport:
    manifest = package.manifest
    library = ChallengeLibraryImport(
        package_key=manifest.package_key,
        display_name=manifest.display_name,
        imported_by_user_id=imported_by_user_id,
    )
    db.session.add(library)
    db.session.flush()

    challenges_by_key = {}
    for specification in manifest.challenges:
        challenge = hikari_models.DesafioHikariModelo(
            name=specification.name,
            category=specification.category,
            description=specification.description,
            type="hikari",
            value=specification.value,
            state=specification.state,
            max_attempts=specification.max_attempts,
        )
        db.session.add(challenge)
        db.session.flush()
        challenges_by_key[specification.key] = challenge
        # A competition should not fail somebody for typing a value with
        # different capitalisation than the log shows.
        sensibilidade = ("case_insensitive" if specification.case_insensitive
                         else "case_sensitive")
        for resposta in specification.respostas_aceitas:
            db.session.add(Flags(challenge_id=challenge.id, type="static",
                                 content=resposta, data=sensibilidade))
        for hint in specification.hints:
            db.session.add(Hints(challenge_id=challenge.id, content=hint.content, cost=hint.cost))
        if specification.difficulty:
            db.session.add(Tags(challenge_id=challenge.id, value=specification.difficulty))
        if specification.lesson:
            db.session.add(ChallengeLesson(challenge_id=challenge.id,
                                           **specification.lesson.dict()))
        db.session.add(
            ChallengeLibraryEntry(
                library_import_id=library.id,
                challenge_id=challenge.id,
                challenge_key=specification.key,
            )
        )

    for specification in manifest.challenges:
        challenge = challenges_by_key[specification.key]
        challenge.requirements = {
            "prerequisites": [
                challenges_by_key[key].id for key in specification.prerequisites
            ]
        }
        if specification.key in package.log_payloads:
            challenge.log_filename = _store_log(
                manifest.package_key,
                specification.key,
                package.log_payloads[specification.key],
            )

    try:
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        raise ChallengeLibraryError(gettext("The library could not be saved")) from error
    return library


def _store_log(package_key: str, challenge_key: str, payload: bytes) -> str:
    filename = f"library-{package_key}-{challenge_key}.json"
    if hikari_models.HikariFiles.query.filter_by(filename=filename).first() is not None:
        raise ChallengeLibraryError(gettext("Log file %(arquivo)s already exists", arquivo=filename))
    location = _uploader().upload(io.BytesIO(payload), filename)
    db.session.add(hikari_models.HikariFiles(filename=filename, location=location))
    return filename


def _uploader() -> object:
    uploaders = {"filesystem": FilesystemUploader, "s3": S3Uploader}
    provider = get_app_config("UPLOAD_PROVIDER") or "filesystem"
    return uploaders[provider]()
