"""Repeatable Chromium exercise for the 2.5 engineering studio."""
import argparse,json,os
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser()
parser.add_argument("--base-url",default="http://127.0.0.1:8006")
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--index-query",default="")
args=parser.parse_args()
url=urlsplit(args.base_url)
if url.scheme!="http" or url.hostname not in {"127.0.0.1","localhost","::1"} or url.username or url.password or url.path not in {"","/"}:
    parser.error("Loopback only")
args.output.mkdir(parents=True,exist_ok=False)
results=[]
with sync_playwright() as runner:
    executable=os.getenv("MEDIKRISTAL_CHROMIUM_EXECUTABLE")
    browser=runner.chromium.launch(**({"executable_path":executable} if executable else {}))
    for width in (1360,390):
        page=browser.new_page(viewport={"width":width,"height":920},accept_downloads=True)
        errors=[];page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(args.base_url.rstrip("/")+"/studio")
        expect(page.locator("#notice")).to_contain_text("Corpus vérifié")
        expect(page.get_by_role("heading",name="Studio de connaissances")).to_be_visible()
        expect(page.locator("#concepts article")).to_have_count(6)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),"Page overflows viewport"
        page.screenshot(path=args.output/f"studio-{width}.png",full_page=True)
        page.locator("#query").fill("SYN-T1")
        page.locator("#locale").select_option("en-CA")
        page.locator("#search button").click()
        expect(page.locator("#concepts article")).to_have_count(2)
        expect(page.locator("#relations")).to_contain_text("synthetic_supports")
        with page.expect_download() as event:
            page.locator("#export").click()
        target=args.output/f"exchange-{width}.json";event.value.save_as(target)
        data=json.loads(target.read_text(encoding="utf-8"))
        assert data["qualification"]=="not_external_conformance" and data["content"]["synthetic"]
        if args.index_query:
            page.locator("#ref-query").fill(args.index_query)
            page.locator("#ref-search button").click()
            expect(page.locator("#ref-results article").first).to_be_visible(timeout=20000)
            page.screenshot(path=args.output/f"reference-{width}.png",full_page=True)
        assert not errors,errors
        page.get_by_role("link",name="Recueil",exact=True).click()
        expect(page).to_have_url(args.base_url.rstrip("/")+"/episodes")
        results.append({"viewport":width,"status":"PASS","checks":["studio","search","language","relationships","download","navigation","no JS error"]+(["reference query"] if args.index_query else [])})
        page.close()
    browser.close()
(args.output/"studio-results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
