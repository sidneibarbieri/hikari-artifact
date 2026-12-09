# Hikari — Copyright (c) 2025-2026 Sidnei Barbieri. Registro INPI BR 51 2026 012310-0. Ver LICENSE.
"""As fases de um incidente, e a janela de tempo de cada uma.

Os oito conjuntos de telemetria contam, na ordem certa, uma única história: o
atacante sonda o portal público, varre e explora a rede, atravessa o perímetro,
abre saída, ganha execução num servidor, mapeia o diretório, coleta e evade, e
por fim toca os arquivos. A ordem não foi inventada — ela está nos próprios
eventos, e cada fase é o conjunto que a registra.

Disso vem uma propriedade que o RESEG 2026 ensinou a valorizar. Cada onda
entrega um conjunto inteiro, e cada pergunta é escopada pelo conjunto que a
responde. Uma agregação sobre um conjunto fica estável no instante em que ele
cai, de modo que a resposta não muda quando a onda seguinte chega — o defeito
de resposta que depende do período considerado fica impossível por construção.
"""

from datetime import datetime, timedelta
from typing import Dict, List

from pydantic import BaseModel


class Fase(BaseModel):
    """Um passo do incidente, a telemetria que o registra e o que ele significa."""

    chave: str
    ordem: int
    nome: str
    # A telemetria exportada que esta fase reancora na sua própria janela.
    conjunto: str
    tatica: str
    narrativa: str
    # Quando esta fase começa, contada em horas desde o início do incidente.
    hora_inicial: int
    duracao_horas: int
    # Os conjuntos do acervo liberados junto com esta fase. Eles chegam já
    # datados, dos incidentes anteriores do mesmo SOC, e não são reancorados:
    # três desafios perguntam pelo carimbo, e mover o tempo os invalidaria.
    acervo: List[str] = []


FASES: List[Fase] = [
    Fase(chave="portal", ordem=1, nome="Sondagem do portal público",
         conjunto="eap", tatica="Reconhecimento",
         narrativa="O firewall de aplicação registra requisições a recursos que a "
                   "aplicação não publica, e tentativas de fazer o servidor buscar "
                   "endereços em nome de quem pediu.",
         hora_inicial=0, duracao_horas=18,
         acervo=["waf", "email",
                 "Multiple Exploit Malware Types Targeting a Single Destination",
                 "Multiple Exploit-Malware Types Targeting a Single Destination",
                 "Denial of Service",
                 "CS-Initial Access-Spearphishing Attachment"]),
    Fase(chave="varredura", ordem=2, nome="Varredura e exploração de rede",
         conjunto="ips", tatica="Acesso Inicial",
         narrativa="A prevenção de intrusão passa a acusar varredura automatizada, "
                   "execução remota de código e tráfego de família maliciosa conhecida.",
         hora_inicial=14, duracao_horas=22,
         acervo=["ips", "Acesso remoto permitido da Internet na porta SSH (22)"]),

    Fase(chave="perimetro", ordem=3, nome="Travessia do perímetro",
         conjunto="alsd", tatica="Descoberta",
         narrativa="O controle de aplicação e o firewall de borda mostram o que foi "
                   "recusado, o que passou, e por onde.",
         hora_inicial=30, duracao_horas=26,
         acervo=["firewall", "vpn",
                 "Number of Concurrent sessions above threshold from an IP"]),
    Fase(chave="saida", ordem=4, nome="Abertura de saída",
         conjunto="utm", tatica="Comando e Controle",
         narrativa="A gestão unificada de ameaças registra bloqueios, túneis e "
                   "serviços incomuns saindo da rede.",
         hora_inicial=48, duracao_horas=30,
         acervo=["dns", "Successful Communication to Cryptocurrency Mining Host"]),
    Fase(chave="execucao", ordem=5, nome="Execução no servidor",
         conjunto="linuxOS", tatica="Execução e Persistência",
         narrativa="A auditoria do servidor guarda os comandos: criação de usuário, "
                   "shell reverso, download de artefato.",
         hora_inicial=72, duracao_horas=20,
         acervo=["CS-Execution-PowerShell", "CS-Execution-PowerShell-2",
                 "CS-Execution-User Execution",
                 "CS-Custom Intelligence-Indicator of Attack"]),
    Fase(chave="diretorio", ordem=6, nome="Mapeamento do diretório",
         conjunto="bloodhoundv2", tatica="Descoberta",
         narrativa="O controlador de domínio responde a enumeração sistemática de "
                   "grupos e permissões — o desenho do caminho até o privilégio.",
         hora_inicial=88, duracao_horas=16,
         acervo=["auth", "nac", "credenciais",
                 "Multiple Login Failures from the Same Source on QRadar",
                 "AD Detecção de possível ataque de bloodhoud",
                 "SOC AD - Detecção de possível ataque de bloodhoud",
                 "SOC AD Múltiplas falhas de login mesmo usuário",
                 "SOC AD Múltiplas falhas de login mesmo usuário (HIKARI_ORG_aff6ac)",
                 "Login failure to a disabled account.",
                 "CS-Credential Access-OS Credential Dumping"]),
    Fase(chave="evasao", ordem=7, nome="Coleta e evasão",
         conjunto="edr", tatica="Evasão de Defesas",
         narrativa="O agente de endpoint acusa empacotamento, carregamento lateral "
                   "de biblioteca e ferramenta de acesso remoto.",
         hora_inicial=100, duracao_horas=18,
         acervo=["edr", "Possible Local Worm Detected",
                 "CS-Defense Evasion-DLL Side-Loading",
                 "CS-Defense Evasion-Disable or Modify Tools",
                 "CS-Machine Learning-Cloud-based ML"]),
    Fase(chave="impacto", ordem=8, nome="Impacto sobre os arquivos",
         conjunto="rbmws", tatica="Impacto",
         narrativa="A auditoria do servidor de arquivos mostra acesso em volume e o "
                   "padrão de comportamento que precede a cifragem.",
         hora_inicial=114, duracao_horas=14,
         acervo=["appdb", "ddos",
                 "Excessive File Download Events From the Same Source IP",
                 "CS-Post-Exploit-Malicious Tool Execution"]),
]


def _indexar_conjuntos() -> Dict[str, Fase]:
    """A fase de cada conjunto, pelo nome que o conjunto tem no índice.

    O nome do arquivo exportado e o nome no índice não são a mesma coisa: a
    telemetria reancorada entra no índice com o nome da fase, não com o nome do
    arquivo de origem. Indexar pelos dois misturaria dois espaços de nomes, e
    `ips` — que é arquivo de uma fase e conjunto do acervo de outra — passaria
    a apontar para a fase errada.

    Um conjunto pertence a uma fase e a uma só. Dois com o mesmo nome fariam um
    desafio abrir antes da evidência que o responde, sem que nada acusasse.
    """
    por_conjunto: Dict[str, Fase] = {}
    for fase in FASES:
        for conjunto in [fase.chave, *fase.acervo]:
            if conjunto in por_conjunto:
                raise ValueError(
                    f"O conjunto {conjunto!r} está em {por_conjunto[conjunto].chave} "
                    f"e em {fase.chave}")
            por_conjunto[conjunto] = fase
    return por_conjunto


POR_CONJUNTO: Dict[str, Fase] = _indexar_conjuntos()


def fase_de(conjunto: str) -> Fase:
    """A fase em que este conjunto do índice é liberado."""
    if conjunto not in POR_CONJUNTO:
        raise ValueError(f"Conjunto sem fase declarada: {conjunto}. "
                         f"Declarados: {', '.join(sorted(POR_CONJUNTO))}")
    return POR_CONJUNTO[conjunto]


def janela_de(fase: Fase, inicio_do_incidente: datetime) -> tuple:
    """O par (começo, fim) desta fase, em tempo absoluto."""
    comeco = inicio_do_incidente + timedelta(hours=fase.hora_inicial)
    return comeco, comeco + timedelta(hours=fase.duracao_horas)
