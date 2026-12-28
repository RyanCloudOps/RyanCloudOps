"""Lee las contribuciones públicas de GitHub y regenera solo el panel de contribuciones.

Lo ejecuta .github/workflows/contribuciones.yml. Necesita GITHUB_TOKEN y LOGIN; no usa dependencias externas.
No escribe nada si las contribuciones no han cambiado y no ha empezado otra semana.
"""
import json, os, urllib.request

import build

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

def fetch():
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"login": os.environ["LOGIN"]}}).encode(),
                                 {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json", "User-Agent": "actualizar-contribuciones"})
    with urllib.request.urlopen(req, timeout=30) as r: res = json.load(r)
    if res.get("errors") or not res["data"]["user"]: raise SystemExit(f"GitHub no devolvió datos: {res.get('errors')}")
    cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [[d["date"], d["weekday"], d["contributionCount"], LEVELS[d["contributionLevel"]]] for w in cal["weeks"] for d in w["contributionDays"]]
    if len(days) < 300: raise SystemExit(f"Calendario incompleto: {len(days)} días")
    return cal["totalContributions"], days

def key(total, days):
    return total, [d for d in days if d[2]], max(d[0] for d in days if d[1] == 0)

if __name__ == "__main__":
    total, days = fetch()
    if key(total, days) == key(build.DATA["total"], build.DATA["days"]): raise SystemExit(print("Sin cambios"))
    build.DATA.update(total=total, days=days)
    (build.HERE / "data.json").write_text(json.dumps(build.DATA), encoding="utf-8")
    for theme, T in build.themes(build.DEFAULT).items(): build.streak(theme, T)
    print(f"Panel actualizado: {total} contribuciones")
