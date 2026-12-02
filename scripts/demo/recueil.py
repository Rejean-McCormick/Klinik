"""Exercise the local intake and synthetic exam loop. Produces PNG and HTML only."""
import argparse
import html
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("--base-url", default="http://127.0.0.1:8005")
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
base = args.base_url.rstrip("/")
url = urlsplit(base)
if url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost", "::1"} or any(
        (url.path, url.username, url.password, url.fragment, url.query)):
    parser.error("Une adresse HTTP de l’atelier local est requise.")
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)
steps = []


def exercise(page, mobile):
    def button(text):
        return page.get_by_role("button", name=text, exact=True)

    def heading(text):
        target = page.get_by_role("heading", name=text, exact=True)
        expect(target).to_be_visible()
        return target

    def shot(title):
        name = f"{len(steps) + 1:02d}.png"
        page.screenshot(path=out / name, animations="disabled")
        steps.append((title, name))

    page.goto(base + "/episodes")
    button("Ventre").click()
    button("Douleur").click()
    button("Pression").click()
    button("3 · Forte").click()
    if not mobile:
        shot("Carte du corps et précision de la douleur")
    button("Démangeaisons").click()
    button("Douleur").click()
    expect(button("3 · Forte")).to_have_attribute("aria-pressed", "true")
    button("4 · Très forte").click()
    button("Toux").click()
    button("Sèche").click()
    button("Fatigue").click()
    pick = button("Voir ma sélection · 4")
    expect(pick).to_be_in_viewport()
    pick.click()
    expect(heading("Votre sélection")).to_be_focused()
    expect(page.locator("#selection .finding-row")).to_have_count(4)
    expect(page.locator("#selection")).to_contain_text("Pression · 4/4 · Très forte")
    shot("Recueil organisé · " + ("mobile" if mobile else "ordinateur"))
    button("Retirer · Démangeaisons · Ventre").click()
    expect(button("Voir ma sélection · 3")).to_be_visible()
    button("Préparer le résumé").click()
    heading("Résumé prêt")
    expect(page.locator("#choices .finding-row")).to_have_count(3)
    shot("Résumé de trois symptômes")
    if mobile:
        return

    button("Continuer vers le questionnaire").click()
    heading("Le scénario comporte-t-il un signal prioritaire ?")
    button("Non").click()
    heading("La fiche fictive décrit-elle une gêne au ventre ?")
    button("Oui").click()
    heading("La gêne revient-elle dans la fiche fictive ?")
    button("Non").click()
    heading("La fiche fictive décrit-elle une quinte de toux ?")
    shot("La fiche Toux suit la fiche Mal de ventre")
    button("Non").click()
    heading("Examens possibles")
    expect(page.get_by_text("10 min pour le premier résultat", exact=False).first).to_be_visible()
    shot("Précision Toux sautée et délais séparés")
    for test in ("le test rapide", "l’examen de confirmation"):
        button("Autoriser " + test).click()
        ack = button("Marquer la tâche simulée terminée")
        expect(ack).to_be_visible(timeout=17000)
        ack.click()
        expect(page.get_by_text("Le résultat doit encore être transmis par le laboratoire simulé.")).to_be_visible()
        page.get_by_text("Laboratoire simulé", exact=True).click()
        form = page.locator('form.lab[data-version="1"]')
        form.locator("select").select_option("positive")
        form.get_by_role("button", name="Transmettre le résultat").click()
        expect(page.locator("#message")).to_have_text("Mise à jour enregistrée.")
    button("Signer et clôturer").click()
    heading("Décision signée")
    correction = page.get_by_role("listitem").filter(has_text="Examen de confirmation")
    correction.get_by_text("Corriger le résultat", exact=True).click()
    form = correction.locator("form.lab")
    form.locator("select").select_option("negative")
    form.get_by_role("button", name="Transmettre la correction").click()
    expect(page.locator(".review-notice")).to_contain_text("avant : Positif")
    button("Revoir la décision").click()
    expect(page.locator("#decision select")).to_be_focused()
    shot("Résultat corrigé et décision à revoir")
    page.get_by_role("link", name="Revenir au dossier d’épisode privé").click()
    heading("Chronologie")
    expect(page.get_by_text("Résultat corrigé", exact=True)).to_be_visible()
    expect(page.get_by_text("Décision à revoir", exact=True)).to_be_visible()
    shot("Dossier et chronologie")


failure = None
try:
    with sync_playwright() as runner:
        api = runner.request.new_context(base_url=base)
        version = api.get("/api/v2/openapi.json")
        local = api.get("/api/v2/intake/session")
        assert version.ok and version.json()["info"]["version"] == "2.4.0"
        assert local.ok and local.json()["local"] is True, "L’atelier local est requis."
        executable = os.environ.get("MEDIKRISTAL_CHROMIUM_EXECUTABLE")
        browser = runner.chromium.launch(**({"executable_path": executable} if executable else {}))
        for width in (1360, 390):
            page = browser.new_page(viewport={"width": width, "height": 920})
            page.set_default_timeout(8000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                exercise(page, width == 390)
                assert not errors, errors
            except Exception:
                page.screenshot(path=out / "echec.png")
                steps.append(("Écran lors de l’échec", "echec.png"))
                raise
            finally:
                page.close()
        browser.close()
except Exception as error:
    failure = str(error)
finally:
    status = "Échec" if failure else "Réussi"
    (out / "resultats.json").write_text(json.dumps({"status": status, "steps": steps, "error": failure},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")
    pictures = "".join(f'<figure><img src="{path}" width="640"><figcaption>{html.escape(caption)}</figcaption></figure>'
                       for caption, path in steps)
    (out / "index.html").write_text(f"""<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>MediKristal 2.4 · Recueil</title>
<style>body{{max-width:70rem;margin:2rem auto;background:#eef5f2;color:#123b32;font:17px system-ui;padding:0 1rem}}
figure{{background:white;border-radius:.6rem;padding:1rem}} img{{max-width:100%;height:auto}}
pre{{white-space:pre-wrap}}</style><h1>MediKristal 2.4 · Recueil cumulatif</h1><h2>{status}</h2>
{f"<pre>{html.escape(failure)}</pre>" if failure else ""}{pictures}</html>""", encoding="utf-8")
print(out / "index.html")
if failure:
    raise SystemExit(failure)
