"""The main sections on one page: adds the year-by-year section to the sections of the topic pages."""


def figures(D, L, B):
    t = L.t

    def by_year():
        Y = D.yearly
        col = lambda k: [round(Y[y][k], 4) for y in D.years]
        rows = [(t("Tutti gli aiuti", "All aid"), col("esl"), "var(--blue)"), (t("Perimetro green", "Green scope"), col("green"), "var(--green)"), (t("Perimetro digitale", "Digital scope"), col("digital"), "var(--sky)")]
        return B.figure("anni", t("Aiuti per anno", "Aid by year"), B.strips(D.years, rows, 1),
                        t("Miliardi di euro, le tre righe sulla stessa scala. Il 2016 parte da maggio", "Billions of euro, the three rows on the same scale. 2016 starts in May") + (t(f", il {D.PARTIAL} si ferma {D.last[0]}", f", {D.PARTIAL} stops at {D.last[1]}") if D.PARTIAL else ""),
                        note=t("I due perimetri sono compresi nel totale e possono sovrapporsi. I primi anni misurano soprattutto l’avvio del registro, non un aumento degli aiuti.",
                               "The two scopes are included in the total and can overlap. The first years mostly measure the register getting under way, not a rise in aid."),
                        table=([t("Anno", "Year"), (t("totale, mld €", "total, €bn"), 2), (t("perimetro green, mld €", "green scope, €bn"), 2), (t("perimetro digitale, mld €", "digital scope, €bn"), 2), t("concessioni", "awards")],
                               [[y, float(Y[y]["esl"]), float(Y[y]["green"]), float(Y[y]["digital"]), int(Y[y]["n"])] for y in D.years]))

    covid = sum(D.yearly[y]["esl"] for y in ("2020", "2021"))
    return dict(by_year=by_year, covid_years=covid)
