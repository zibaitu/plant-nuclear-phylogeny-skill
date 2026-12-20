"""Resume the project tree workflow from evidence, never from guessed paper status."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

HERE = Path(__file__).resolve().parent
STAGES = ("检索与取样", "逐种覆盖", "精读和原图", "未决分支", "加倍事件与 WGDI",
          "拓扑与证据", "绘图", "验图和复核")
REQUIRED = {
    "species.tsv": (1, "id scientific_name group syntenic_blocks syntenic_genes ploidy_display"),
    "papers.tsv": (1, "id source status notes"),
    "coverage.tsv": (2, "id status refs search"),
    "events.tsv": (5, "event_id event descendant_ids evidence literature_ks reference"),
    "tree.nwk": (6, ""),
    "evidence.tsv": (6, "key refs figure decision"),
}
DETAIL = {"searches.tsv": 1, "reading.tsv": 3, "figures.tsv": 3,
          "nodes.tsv": 4, "conflicts.tsv": 6}
INPUTS = [*REQUIRED, *DETAIL, "replacements.tsv", "tentative.txt", "audit_mode.txt"]
FIELDS = ["stage", "kind", "key", "task", "scope"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def snapshot(folder, names):
    return {name: digest(folder / name) for name in names}


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    temp = Path(tmp.name)
    try:
        # On Windows a progress reader can briefly hold the destination open.
        for attempt in range(5):
            try:
                temp.replace(path)
                break
            except PermissionError:
                if os.name != "nt" or attempt == 4:
                    raise
                time.sleep(0.1 * (attempt + 1))
    finally:
        temp.unlink(missing_ok=True)


def rows(path):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def task(stage, kind, key, reason):
    return dict(stage=str(stage), kind=kind, key=key, task=" ".join(reason.split()), scope="tree")


def preflight(folder):
    gaps = []
    for name, (stage, fields) in REQUIRED.items():
        path = folder / name
        if not path.is_file() or not path.stat().st_size:
            gaps.append(task(stage, "input", name, "准备并核对 " + name))
        elif fields:
            with path.open(encoding="utf-8-sig") as f:
                header = f.readline().rstrip("\r\n").split("\t")
            missing = [k for k in fields.split() if k not in header]
            if missing:
                gaps.append(task(stage, "columns", name, "缺列 " + ", ".join(missing)))
    if gaps:
        for name in ("searches.tsv", "reading.tsv", "figures.tsv"):
            if not rows(folder / name):
                gaps.append(task(DETAIL[name], "record", name, "补充实际检索、阅读或图号记录"))
    return gaps


def rscript():
    exe = os.environ.get("RSCRIPT") or shutil.which("Rscript")
    if exe:
        return exe
    for key, suffix in (("R_HOME", "bin/Rscript.exe"), ("LOCALAPPDATA", "Programs/R/R-*/bin/Rscript.exe"),
                        ("ProgramFiles", "R/R-*/bin/Rscript.exe")):
        if os.environ.get(key):
            paths = sorted(Path(os.environ[key]).glob(suffix))
            if paths:
                return paths[-1]
    raise FileNotFoundError("找不到 Rscript，请检查 R 安装路径或设置 RSCRIPT。")


def execute(args):
    env = os.environ.copy()
    if os.name == "nt":
        env["LC_ALL"] = "English_United States.utf8"
    result = subprocess.run(args, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace")
    print(result.stdout, end="")
    return result


def run(args):
    d = args.directory.resolve()
    d.mkdir(parents=True, exist_ok=True)
    state_file = d / "project_state.json"
    prior = json.loads(state_file.read_text("utf-8")) if state_file.exists() else {}
    if prior and args.order != prior["order"]:
        raise SystemExit("该目录已有其他目的记录，请使用对应结果目录。")
    state = dict(order=args.order, stage_names=STAGES, workflow=args.workflow or prior.get("workflow", "project"),
                 outputs={}, stages=["waiting"] * 8)
    queue = []
    stage = 1

    def record(status, next_stage):
        state.update(status=status, next_stage=next_stage, updated=datetime.now(timezone.utc).isoformat(),
                     inputs=snapshot(d, INPUTS), pending=len(queue))
        save(state_file, (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode())
        print(f"{status} | 待办 {len(queue)}" +
              (f" | 第 {next_stage}/8 阶段 {STAGES[next_stage-1]}" if next_stage else ""))

    def worklist(*, write=True):
        queue.sort(key=lambda q: int(q["stage"]))
        tables = (("work_queue.tsv", FIELDS), ("audit_gaps.tsv", FIELDS[1:]))
        for name, fields in tables if write else ():
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=fields, delimiter="\t", extrasaction="ignore",
                                    lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
            writer.writeheader()
            writer.writerows(queue)
            save(d / name, buf.getvalue().encode())
        blocked = {(r["kind"], r["key"]) for r in rows(d / "blocked.tsv")
                   if all((r.get(k) or "").strip() for k in ("kind", "key", "tried", "reason", "resume_when"))}
        active = [q for q in queue if (q["kind"], q["key"]) not in blocked]
        state["blocked_count"] = len(queue) - len(active)
        state["next_task"] = active[0] if active else None
        for q in queue:
            state["stages"][int(q["stage"])-1] = "pending"
        if active:
            print("下一项", active[0]["key"], active[0]["task"])
        return int(active[0]["stage"]) if active else None

    mode_file = d / "audit_mode.txt"
    if args.audit_mode:
        save(mode_file, (args.audit_mode + "\n").encode())
    state["audit_mode"] = mode_file.read_text("utf-8-sig").strip() if mode_file.exists() else None
    scripts = ["project.py", "review.R", "plot.R", "route.R", "event_markers.R", "check.py"]
    templates = HERE / "templates" / args.order
    scripts += [str(p.relative_to(HERE)) for p in templates.glob("*") if p.is_file()]
    state["scripts"] = snapshot(HERE, scripts)
    inputs = snapshot(d, INPUTS)
    same = inputs == prior.get("inputs") and state["scripts"] == prior.get("scripts")
    report = d / "review.md"
    cached = prior.get("outputs", {})
    if (same and cached and prior.get("status") in ("review", "partial", "complete")
            and snapshot(d, cached) == cached and snapshot(d, prior["checks"]) == prior["checks"]):
        state.update(outputs=cached, checks=prior["checks"], stages=prior["stages"], coverage=prior["coverage"],
                     previous_report=prior["previous_report"])
        queue = rows(d / "work_queue.tsv")
        first = worklist(write=False)
        reviewed = prior.get("review_sha256") and prior["review_sha256"] == digest(report)
        if args.finish:
            if not report.is_file() or not report.read_text("utf-8-sig").strip() or digest(report) == state["previous_report"]:
                state["stages"][7] = "visual_review"
                record("review", 8)
                print("请先完成本轮图面、文献与拓扑复核，并更新 review.md。")
                return 2
            reviewed = True
        if reviewed:
            state["stages"][7] = "reviewed"
            state["review_sha256"] = digest(report)
            record("partial" if queue else "complete", first)
        else:
            state["stages"][7] = "visual_review"
            record("review", 8)
        return 0
    if args.finish:
        print("本轮尚未验图或输入、输出发生变化，先重新审查，不能直接结项。")
    record("running", prior.get("next_stage") or stage)
    try:
        queue = preflight(d)
        if queue:
            save(d / "event_audit.tsv", b"event_id\tevent\treference\tstatus\treason\n")
            first = worklist()
            record("work" if first else "blocked", first)
            return 2
        stage = 6
        record("running", stage)
        cmd = [rscript(), "--vanilla", HERE / "plot.R"]
        audit = execute([*cmd, d, args.order, "project", "--audit-only"])
        queue = rows(d / "work_queue.tsv")
        expected_stop = any(s in audit.stdout for s in ("Tree audit blocked", "Joint audit pending", "AUDIT_MODE_REQUIRED"))
        if audit.returncode and (not expected_stop or not queue or any(q["kind"] == "audit" for q in queue)):
            raise ValueError(audit.stdout)
        state["stages"][:6] = ["checked"] * 6
        species = rows(d / "species_reading.tsv")
        state["coverage"] = {"direct_fully_read": sum(int(r["count"]) > 0 for r in species),
                             "species": len(species)}
        first = worklist()
        if audit.returncode:
            choice = "AUDIT_MODE_REQUIRED" in audit.stdout
            state["choice_required"] = choice
            record("work" if first else ("choice" if choice else "blocked"), first)
            return 2
        # R creates missing review table headers on the first audit.
        audited = snapshot(d, INPUTS)
        if any(audited[name] != value for name, value in inputs.items() if value or name not in DETAIL):
            raise ValueError("审查期间输入已变化，请重新运行。")
        label = args.order + ("_CONFIRMED_EVENTS" if queue else "")
        files = [label + "_project" + ext for ext in (".pdf", ".svg")]
        preview = d / ".project-preview"
        rendered = [*files, "project_render.tsv"]
        resume_plot = same and prior.get("preview") and snapshot(preview, rendered) == prior["preview"]
        if resume_plot:
            state["preview"] = prior["preview"]
            state["stages"][6] = "rendered"
        if args.through == 6:
            if resume_plot:
                record("rendered", 8)
            else:
                record("ready", 7)
            return 0
        stage = 8 if resume_plot else 7
        record("running", stage)
        with tempfile.TemporaryDirectory(dir=d, prefix=".project-") as scratch:
            tmp = Path(scratch)
            for name, value in audited.items():
                if value:
                    shutil.copyfile(d / name, tmp / name)
            if resume_plot:
                for name in rendered:
                    shutil.copyfile(preview / name, tmp / name)
                shutil.copyfile(d / "event_audit.tsv", tmp / "event_audit.tsv")
            else:
                plot = execute([*cmd, tmp, args.order, "project"])
                if plot.returncode or not all((tmp / name).is_file() for name in rendered):
                    raise ValueError(plot.stdout or "未生成本轮 PDF 和 SVG。")
            if snapshot(tmp, INPUTS) != audited or snapshot(d, INPUTS) != audited:
                raise ValueError("绘图期间输入已变化，请重新运行。")
            state["stages"][6] = "rendered"
            if not resume_plot:
                preview.mkdir(exist_ok=True)
                for name in rendered:
                    save(preview / name, (tmp / name).read_bytes())
                state["preview"] = snapshot(preview, rendered)
            if args.through == 7:
                record("rendered", 8)
                return 0
            stage = 8
            record("running", stage)
            check = execute([sys.executable, "-X", "utf8", HERE / "check.py", tmp, label, "project"])
            if check.returncode:
                state.pop("preview", None)
                raise ValueError(check.stdout)
            if snapshot(d, INPUTS) != audited or digest(tmp / "event_audit.tsv") != digest(d / "event_audit.tsv"):
                raise ValueError("验图期间输入或事件审查表已变化，请重新运行。")
            for name in rendered:
                save(d / name, (tmp / name).read_bytes())
        state.pop("preview", None)
        state.update(outputs=snapshot(d, files), previous_report=digest(report),
                     checks=snapshot(d, ["work_queue.tsv", "event_audit.tsv", "project_render.tsv",
                                         "species_reading.tsv", "audit_gaps.tsv"]))
        state["stages"][7] = "visual_review"
        record("review", 8)
        print("自动验图已通过。请逐区核图、核对原文和拓扑，更新 review.md 后运行 --finish。")
        return 2 if args.finish else 0
    except (OSError, ValueError, csv.Error) as exc:
        state["outputs"] = {}
        state["error"] = str(exc)
        queue = [q for q in queue if q["kind"] != "audit"]
        queue.append(task(stage, "error", STAGES[stage-1], str(exc) or "检查本阶段日志"))
        try:
            worklist()
        except (OSError, ValueError, csv.Error) as issue:
            state["error"] += "\n" + str(issue)
            state["stages"][stage-1] = "error"
        print(state["error"], file=sys.stderr)
        record("error", stage)
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("order")
    parser.add_argument("--workflow", choices=["both", "project"])
    parser.add_argument("--audit-mode", choices=["joint", "split"])
    parser.add_argument("--through", type=int, choices=[6, 7, 8], default=8)
    parser.add_argument("--finish", action="store_true", help="Confirm manual review after automatic checks")
    options = parser.parse_args()
    if not re.fullmatch("[A-Za-z][A-Za-z0-9_-]*", options.order):
        parser.error("Use a Latin order name.")
    sys.exit(run(options))
