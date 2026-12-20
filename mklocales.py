#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 The Blueberry Pie OS Authors
"""
usage: mklocales.py LOCALEDEF FREEBSD_SHARE MAPS OUTDIR

Makes the locale tree OUTDIR/<locale>/LC_* from FreeBSD's locale sources,
as FreeBSD's share/*def and share/*def_unicode Makefiles do, except the
locales in LEFT_OUT. ADDED_LINKS gives five locales the categories those
Makefiles lack, from the data their UTF-8 forms use. It fails if a locale
lacks a category.

  LOCALEDEF      adv_cmds' localedef, built for the build machine
  FREEBSD_SHARE  FreeBSD's share/ directory
  MAPS           FreeBSD's tools/tools/locale/etc/final-maps
  OUTDIR         the locale tree to make
"""
import concurrent.futures
import os
import re
import subprocess
import sys

CATEGORIES = {
    "ctypedef": "LC_CTYPE",
    "colldef": "LC_COLLATE",
    "colldef_unicode": "LC_COLLATE",
    "monetdef": "LC_MONETARY",
    "monetdef_unicode": "LC_MONETARY",
    "numericdef": "LC_NUMERIC",
    "numericdef_unicode": "LC_NUMERIC",
    "timedef": "LC_TIME",
    "msgdef": "LC_MESSAGES",
    "msgdef_unicode": "LC_MESSAGES",
}

LEFT_OUT = {"hi_IN.ISCII-DEV"}

ADDED_LINKS = [
    ("sl_SI.ISO8859-2", "hr_HR.ISO8859-2", "LC_MESSAGES"),
    ("sl_SI.ISO8859-2", "sr_RS.ISO8859-2", "LC_MESSAGES"),
    ("nl_NL.ISO8859-15", "nl_BE.ISO8859-1", "LC_MESSAGES"),
    ("nl_NL.ISO8859-15", "nl_BE.ISO8859-15", "LC_MESSAGES"),
    ("en_US.US-ASCII", "zh_TW.Big5", "LC_NUMERIC"),
]

CTYPE_ONLY = {"C.UTF-8", "UTF-8"}


def makefile_lists(path):
    lists = {"LOCALES": [], "SAME": [], "LOCALES_MAPPED": [], "SYMPAIRS": [], "CLDR_VERSION": None}
    for line in open(path):
        m = re.match(r"(LOCALES|SAME|LOCALES_MAPPED|SYMPAIRS)\+=\s*(.*)", line)
        if m:
            words = m.group(2).split()
            lists[m.group(1)].append(words[0] if m.group(1) == "LOCALES" else tuple(words[:2]))
        m = re.match(r'CLDR_VERSION=\s*"([^"]+)"', line)
        if m:
            lists["CLDR_VERSION"] = m.group(1)
    return lists


def category_file(cat):
    return os.path.join(cat, cat) if cat == "LC_MESSAGES" else cat


def charmap(maps, locale):
    enc = locale.rsplit(".", 1)[1].split("@")[0]
    return os.path.join(maps, "map." + enc)


def localedef(tool, args, workdir):
    r = subprocess.run([tool] + args, cwd=workdir, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("localedef %s: %s" % (" ".join(args), r.stderr.strip()))


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__.strip())
    tool, share, maps, out = (os.path.abspath(a) for a in sys.argv[1:5])
    work = os.path.join(out, ".work")
    os.makedirs(work, exist_ok=True)
    jobs = []
    links = []

    for d, cat in CATEGORIES.items():
        src = os.path.join(share, d)
        lists = makefile_lists(os.path.join(src, "Makefile"))
        cldr = lists["CLDR_VERSION"]
        if cat == "LC_COLLATE" and not cldr:
            raise RuntimeError("%s/Makefile: no CLDR_VERSION" % d)
        source_of = {t[:-len(".src")]: s[:-len(".src")] for s, t in lists["SYMPAIRS"]}
        for loc in lists["LOCALES"]:
            if loc in LEFT_OUT:
                continue
            dest = os.path.join(out, loc, category_file(cat))
            if cat == "LC_CTYPE":
                args = ["-l", "-D", "-U", "-c", "-w", os.path.join(maps, "widths.txt"),
                        "-f", charmap(maps, loc),
                        "-i", os.path.join(src, source_of.get(loc, loc) + ".src"),
                        os.path.join(work, loc)]
                jobs.append((args, os.path.join(work, loc + "." + cat), dest))
            elif cat == "LC_COLLATE":
                args = ["-l", "-D", "-U", "-i", os.path.join(src, loc + ".src"), "-V", cldr,
                        "-f", charmap(maps, loc), os.path.join(work, loc)]
                jobs.append((args, os.path.join(work, loc + "." + cat), dest))
            else:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(os.path.join(src, loc + ".src"), "rb") as f, open(dest, "wb") as o:
                    for line in f:
                        if not re.match(rb"#$|# ", line):
                            o.write(line)
        for f, t in lists["LOCALES_MAPPED"]:
            if f in LEFT_OUT or t in LEFT_OUT:
                continue
            dest = os.path.join(out, t, cat)
            args = ["-l", "-D", "-U", "-i", os.path.join(src, f + ".src"), "-V", cldr,
                    "-f", charmap(maps, t), os.path.join(work, t)]
            jobs.append((args, os.path.join(work, t + "." + cat), dest))
        for f, t in lists["SAME"]:
            if f in LEFT_OUT or t in LEFT_OUT:
                continue
            links.append((f, t, cat))

    def run(job):
        args, made, dest = job
        localedef(tool, args, work)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        os.replace(made, dest)

    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        list(pool.map(run, jobs))

    links.append(("C.UTF-8", "UTF-8", "LC_CTYPE"))

    for f, t, cat in sorted(links):
        dest = os.path.join(out, t, category_file(cat))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.lexists(dest):
            os.remove(dest)
        up = "../../" if cat == "LC_MESSAGES" else "../"
        os.symlink(up + f + "/" + category_file(cat), dest)

    for f, t, cat in ADDED_LINKS:
        dest = os.path.join(out, t, category_file(cat))
        if os.path.lexists(dest):
            raise RuntimeError("%s: FreeBSD's Makefiles make it" % dest)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        up = "../../" if cat == "LC_MESSAGES" else "../"
        os.symlink(up + f + "/" + category_file(cat), dest)
    os.rmdir(work)

    missing = []
    for loc in sorted(os.listdir(out)):
        cats = ["LC_CTYPE"] if loc in CTYPE_ONLY else sorted(set(CATEGORIES.values()))
        for cat in cats:
            path = os.path.join(out, loc, category_file(cat))
            if not os.path.isfile(path) or os.path.getsize(path) == 0:
                missing.append("%s/%s" % (loc, category_file(cat)))
    if missing:
        raise RuntimeError("locales lack categories: " + " ".join(missing))


if __name__ == "__main__":
    main()
