#!/usr/bin/env python3
"""Builds the extra releases the on-platform tests need. Test repo only; never part of a real release.

  core/releases/1.0.0-36/        N+1 (a real generated release; persona carries a visible marker)
  onplatform/pointers/36.json    the pointer for it (main's own pointer stays on 35)
  onplatform/fixtures/<name>/    bad releases that must be refused or rolled back
Run from the repo root: python3 onplatform/make_fixtures.py
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sha(b): return hashlib.sha256(b).hexdigest()
def jd(o): return (json.dumps(o, indent=2, ensure_ascii=False) + "\n").encode()
def put(rel, data):
    p = os.path.join(ROOT, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(data)

# --- N+1: build in a temp copy so main's sources stay at 35
tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "r")
shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("onplatform", "core/releases", "template", "wolf-core-release.json"))
meta = json.load(open(os.path.join(dst, "core/meta.json")))
meta["version"] = "1.0.0 (36)"; meta["changelog"] = "Test release: calmer one-line status replies."
json.dump(meta, open(os.path.join(dst, "core/meta.json"), "w"), indent=2)
open(os.path.join(dst, "core/src/wolf-persona.md"), "a").write("\nTest marker: N+1 release.\n")
subprocess.run([sys.executable, os.path.join(dst, "tools/build_release.py")], check=True, capture_output=True)
shutil.rmtree(os.path.join(ROOT, "core/releases/1.0.0-36"), ignore_errors=True)
shutil.copytree(os.path.join(dst, "core/releases/1.0.0-36"), os.path.join(ROOT, "core/releases/1.0.0-36"))
put("onplatform/pointers/36.json", open(os.path.join(dst, "wolf-core-release.json"), "rb").read())
idx36 = json.load(open(os.path.join(ROOT, "core/releases/1.0.0-36/release.json")))

def fixture(name, version, changelog, edit, min_kernel=1, extra_files=None):
    idx = json.loads(json.dumps(idx36)); idx["version"] = version; idx["changelog"] = changelog; idx["minKernel"] = min_kernel
    for rel, data in (extra_files or {}).items(): put("onplatform/fixtures/%s/%s" % (name, rel), data)
    edit(idx)
    ib = jd(idx); put("onplatform/fixtures/%s/release.json" % name, ib)
    ptr = {"template": "Wolf core", "version": version, "changelog": changelog, "kernel": 1, "minKernel": min_kernel,
           "release": "onplatform/fixtures/%s/release.json" % name, "bytes": len(ib), "sha256": sha(ib)}
    put("onplatform/fixtures/%s/pointer.json" % name, jd(ptr))
    return ptr
def entry(idx, i): return next(f for f in idx["files"] if f["id"] == i)

# 37 smoke: every checksum is right, but the router has no House rules heading, so the smoke test must fail
router = open(os.path.join(ROOT, "core/releases/1.0.0-36/wolf-test-live-router.md"), "rb").read()
bad_router = router.replace(b"## House rules", b"## House notes", 1); assert bad_router != router
def e37(idx):
    f = entry(idx, "wolf-router"); f["path"] = "onplatform/fixtures/smoke/wolf-test-live-router.md"; f["bytes"] = len(bad_router); f["sha256"] = sha(bad_router)
fixture("smoke", "1.0.0 (37)", "Fixture: the smoke test must fail.", e37, extra_files={"wolf-test-live-router.md": bad_router})
# 38 badsha: the index claims a checksum the roster file does not have
def e38(idx):
    f = entry(idx, "wolf-roster"); h = f["sha256"]; f["sha256"] = h[:-1] + ("0" if h[-1] != "0" else "1")
fixture("badsha", "1.0.0 (38)", "Fixture: one file does not match its checksum.", e38)
# 39 kernel2: needs a newer kernel than 1
fixture("kernel2", "1.0.0 (39)", "Fixture: needs a newer kernel.", lambda idx: None, min_kernel=2)
# 40 foreign: another id root entirely
def e40(idx):
    idx["idRoot"] = "wolf-other-"
    for f in idx["files"]: f["live"] = "wolf-other-live-" + f["id"][5:]
fixture("foreign", "1.0.0 (40)", "Fixture: a release for another id root.", e40)
# 41 offrule: the right root, but the router's live id is a platform-managed pointer id
def e41(idx): entry(idx, "wolf-router")["live"] = "wolf-router"
fixture("offrule", "1.0.0 (41)", "Fixture: a live id that breaks the naming rule.", e41)
# 42 nodesc: a description that does not start with Wolf only:
def e42(idx): entry(idx, "wolf-wake")["description"] = "Do this first. Wolf only: no."
fixture("nodesc", "1.0.0 (42)", "Fixture: a description without the Wolf only: start.", e42)
print("made 36 + 6 fixtures")
