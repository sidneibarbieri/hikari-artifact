/*
 * Hikari ECharts theme for the CTFd admin panel.
 *
 * Problem: CTFd's /admin/statistics calls echarts.init(el) without a
 * named theme, so charts render with the default Bootstrap-era palette
 * (#5470c6 blue bars, #ee6666 red pies, #91cc75 greens) which clashes
 * with the Hikari dark identity. The axis/legend/title colors are also
 * fixed dark-on-light grey, illegible on our dark surfaces.
 *
 * Approach: monkey-patch echarts.init so every chart created after this
 * script runs gets the 'hikari' theme. This is the smallest surface that
 * survives CTFd updates to statistics.js — we never touch the chart
 * series logic, only colors and text.
 *
 * Loaded via register_admin_plugin_script (CTFd's stylesheet API for JS).
 */
(function () {
    "use strict";

    function applyTheme() {
        if (typeof window.echarts === "undefined") {
            // statistics.js bundles echarts as a module import; the global
            // is not always set. In that case the page-level script wins
            // and our theme will not apply. We still set up the global if
            // it appears later via dynamic import.
            return;
        }
        if (window.echarts.__hikariThemeApplied) return;

        var raiz = getComputedStyle(document.documentElement);
        function token(nome) {
            return raiz.getPropertyValue("--hikari-" + nome).trim();
        }
        var hk = {
            surface2:  token("surface-2"),
            border:    token("border"),
            text:      token("text"),
            textMuted: token("text-muted"),
            primary:   token("primary"),
        };

        // The same series order as the live scoreboard, read from tokens.css
        // so the charts follow the palette without repeating its values.
        var palette = ["primary", "accent", "info", "text", "text-muted"].map(token);

        var theme = {
            color: palette,
            backgroundColor: "transparent",
            textStyle: { color: hk.text },
            title: {
                textStyle: { color: hk.text, fontWeight: "600" },
                subtextStyle: { color: hk.textMuted },
            },
            legend: {
                textStyle: { color: hk.text },
                inactiveColor: hk.textMuted,
            },
            tooltip: {
                backgroundColor: hk.surface2,
                borderColor: hk.border,
                textStyle: { color: hk.text },
                axisPointer: {
                    lineStyle: { color: hk.primary },
                    crossStyle: { color: hk.primary },
                },
            },
            // Cartesian axes shared style. Applied for every category and
            // value axis on bar / line / scatter charts.
            categoryAxis: axisStyle(),
            valueAxis: axisStyle(),
            logAxis: axisStyle(),
            timeAxis: axisStyle(),
            grid: {
                borderColor: hk.border,
            },
            line: { itemStyle: { borderWidth: 1 }, lineStyle: { width: 2 } },
            bar: { itemStyle: { borderRadius: [3, 3, 0, 0] } },
            pie: { itemStyle: { borderColor: token("bg"), borderWidth: 1 } },
            dataZoom: {
                backgroundColor: "transparent",
                dataBackgroundColor: hk.surface2,
                fillerColor: "rgba(" + token("primary-rgb") + ", 0.18)",
                handleColor: hk.primary,
                handleSize: "100%",
                textStyle: { color: hk.textMuted },
                borderColor: hk.border,
            },
        };

        function axisStyle() {
            return {
                axisLine: { lineStyle: { color: hk.border } },
                axisTick: { lineStyle: { color: hk.border } },
                axisLabel: { color: hk.textMuted, fontSize: 11 },
                splitLine: { lineStyle: { color: hk.border, type: "dashed" } },
                splitArea: { areaStyle: { color: ["transparent", "transparent"] } },
            };
        }

        window.echarts.registerTheme("hikari", theme);

        // Monkey-patch init so call sites that don't pass a theme still
        // get the Hikari palette. Charts already initialized before our
        // script ran will be re-skinned via the postInit pass below.
        var originalInit = window.echarts.init;
        window.echarts.init = function (dom, theme, opts) {
            if (theme === undefined || theme === null) {
                theme = "hikari";
            }
            return originalInit.call(window.echarts, dom, theme, opts);
        };

        // Re-skin any chart that was initialized before the monkey-patch.
        // echarts.getInstanceByDom retrieves the live instance; setOption
        // with merge=true applies our palette without breaking the data.
        if (typeof window.echarts.getInstanceByDom === "function") {
            document.querySelectorAll("[_echarts_instance_]").forEach(function (el) {
                var chart = window.echarts.getInstanceByDom(el);
                if (!chart) return;
                try {
                    chart.setOption({ color: palette }, false);
                } catch (e) {
                    /* charts disposed mid-render — safe to ignore */
                }
            });
        }

        window.echarts.__hikariThemeApplied = true;
    }

    // CTFd's statistics.js bundles echarts as an ES module so the global
    // may appear only after the page's main entrypoint executes. Try at
    // DOMContentLoaded and again after a short delay to cover both
    // bundling strategies.
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", applyTheme);
    } else {
        applyTheme();
    }
    setTimeout(applyTheme, 300);
    setTimeout(applyTheme, 1500);
})();
