#!/usr/bin/env python3
"""Explicitly author the built-in synthetic fixture in a NEW isolated Kristal workspace."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"backend"))
from medikristal import knowledge, synthetic as syn, native_candidate
from medikristal.util import canonical_json

ROLE_CONTRACTS={
    "identity-registry.json":"kristal.v11.identity-registry",
    "semantic-graph.json":"kristal.v11.semantic-graph",
    "external-crosswalk.json":"kristal.v11.external-crosswalk",
    "dictionary-catalog.json":"kristal.v11.dictionary-catalog",
    "engineering-knowledge.json":"medikristal.engineering-release-content",
    **{n:"kristal.v11.curated-dictionary" for n in native_candidate.LEXICAL_FILES},
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(workspace,kit,framework,pack):
    workspace,kit,framework,pack=(Path(p).resolve() for p in (workspace,kit,framework,pack))
    if workspace.exists():
        raise ValueError("Refusing existing workspace; recover/inspect separately with the Kit.")
    if any(workspace.is_relative_to(p) or p.is_relative_to(workspace) for p in (kit,framework,pack)):
        raise ValueError("Workspace must be isolated from tooling repositories.")
    kit_script=kit/"tools/kristal.py"
    pack_script=pack/"tools/v11_integration.py"
    if not all(p.is_file() for p in (kit_script,pack_script,framework/"tools/v11/validate_v11.py")):
        raise ValueError("Full pinned Kit, Framework and Integration Pack checkouts required.")
    workspace.parent.mkdir(parents=True,exist_ok=True)
    content=knowledge.select_release(syn.models(),syn.protocols())
    files=native_candidate.lexical_candidate(content)
    # Init is the only command that creates the workspace. No --force, no
    # existing workspace mutation, no publish-v9, activate-v9 or network action.
    commands=[]
    def call(script,*args):
        command=[sys.executable,str(script),*map(str,args)]
        result=subprocess.run(command,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=120)
        commands.append({"tool":script.name,"operation":str(args[0]),"exit_code":result.returncode,
                         "stdout":result.stdout,"stderr":result.stderr})
        if result.returncode:
            raise RuntimeError(f"{script.name} {args[0]} failed: {result.stdout}\n{result.stderr}")
        return result.stdout
    call(kit_script,"init",workspace,"--slug","medikristal-synthetic","--title","MediKristal Engineering","--profile","open")
    proof=workspace/"derived"/"medikristal"
    proof.mkdir(parents=True,exist_ok=False)
    try:
        call(kit_script,"classify",workspace,"--archetype","ARK-15","--arketype-version","1.6.0",
             "--organization","hybrid","--structure-mode","hybrid","--domain","medical-engineering",
             "--variant-description","Existing medi-connaissances recipe: ARK-01, ARK-04, ARK-08; synthetic fixture only")
        folder=workspace/"canon"/"domain"/"medikristal"
        folder.mkdir(parents=True,exist_ok=False)
        for name,contract in ROLE_CONTRACTS.items():
            path=folder/name
            path.write_bytes(canonical_json(content) if name=="engineering-knowledge.json" else files[name])
            call(kit_script,"register-artifact",workspace,"--file",path.relative_to(workspace).as_posix(),
                 "--artifact-id","urn:medikristal:synthetic:"+name.removesuffix(".json"),
                 "--contract-id",contract,"--contract-version","1.0" if name=="engineering-knowledge.json" else "11.0")
        # The candidate sidecar is retained as source evidence, not registered as
        # a reviewed mapping or used to issue canonical IDs.
        (proof/"medical-profile-sidecar.json").write_bytes(files["medical-profile-sidecar.json"])
        (proof/"candidate-manifest.json").write_bytes(files["candidate-manifest.json"])
        role_args=[]
        for option,name in (("registry","identity-registry.json"),("graph","semantic-graph.json"),
                            ("crosswalk","external-crosswalk.json"),("catalog","dictionary-catalog.json")):
            role_args.extend(("--"+option,(folder/name).relative_to(workspace).as_posix()))
        call(kit_script,"enable-v11",workspace,*role_args)
        call(kit_script,"check-v11",workspace)
        call(kit_script,"check",workspace)
        call(kit_script,"build-v9",workspace)
        qualification=json.loads(call(kit_script,"qualify-v11",workspace,"--framework",framework,"--integration-pack",pack,"--locales","fr-CA,en-CA"))
        if qualification.get("valid") is not True or qualification.get("reference_coverage_match") is not True:
            raise ValueError("Kit qualification did not confirm exact reference coverage.")
        (proof/"kit-qualification.json").write_bytes(native_candidate.json_bytes(qualification))
        pack_args=["--framework",framework]
        for i in range(0,len(role_args),2):pack_args.extend((role_args[i],workspace/role_args[i+1]))
        check=json.loads(call(pack_script,"check",*pack_args))
        if check.get("valid") is not True:
            raise ValueError("Integration Pack did not confirm the pinned input.")
        (proof/"pack-check.json").write_bytes(native_candidate.json_bytes(check))
        call(pack_script,"view",*pack_args,"--locale","fr-CA","--out",proof/"view-fr-CA.json")
        call(pack_script,"view",*pack_args,"--locale","en-CA","--out",proof/"view-en-CA.json")
        state=workspace/"build/v9/state-snapshot.json"
        if not state.is_file():
            raise ValueError("Kit state snapshot missing.")
        state_doc=json.loads(state.read_text(encoding="utf-8"))
        # The application consumes only verified engineering artifacts from this
        # exact workspace; this receipt is a local observation, not a signature.
        paths=[*folder.glob("*.json"),state,workspace/"canon/state.index.json",
               proof/"medical-profile-sidecar.json",proof/"candidate-manifest.json",
               proof/"pack-check.json",proof/"kit-qualification.json",proof/"view-fr-CA.json",proof/"view-en-CA.json",
               workspace/"build/v9/build-receipt.json",workspace/".kristal/v11/authoring.json"]
        receipt={"format":"medikristal.kristal-engineering-read-receipt/2",
                 "profile":native_candidate.PROFILE,"clinical_admission":False,
                 "publication":"not_published","activation":"not_activated",
                 "registrar":"Kristal Authoring Kit","state":state_doc,
                 "source_file":knowledge.file_descriptor(content),
                 "files":{p.relative_to(workspace).as_posix():sha(p) for p in paths}}
        (proof/"receipt.json").write_bytes(native_candidate.json_bytes(receipt))
        return proof/"receipt.json"
    finally:
        (proof/"commands.json").write_bytes(native_candidate.json_bytes(commands))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("workspace","kit","framework","pack"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    print(build(a.workspace,a.kit,a.framework,a.pack))
