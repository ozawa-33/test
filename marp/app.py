import os
import re
import subprocess
import tempfile

from flask import Flask, jsonify, render_template, request, send_file

app = Flask(__name__)

MARP_CMD = "marp"  # PATH に marp-cli が入っていること


def _run_marp(markdown: str, args: list[str], output_file: str | None = None) -> bytes:
    """markdown を stdin で marp に渡し、stdout または output_file からバイト列を返す。"""
    cmd = [MARP_CMD] + args + ["--stdin"]
    if output_file:
        cmd += ["--output", output_file]
    else:
        cmd += ["--output", "-"]

    result = subprocess.run(
        cmd,
        input=markdown.encode("utf-8"),
        capture_output=True,
        timeout=60,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", errors="replace"))

    if output_file:
        with open(output_file, "rb") as f:
            return f.read()
    return result.stdout


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/render", methods=["POST"])
def api_render():
    """1 枚分の Markdown を受け取り、レンダリング済み HTML を返す。"""
    data = request.get_json(force=True)
    slide_md = data.get("markdown", "")
    theme = data.get("theme", "default")

    # フロントマター付き Markdown を組み立て（テーマ指定）
    front = f"---\nmarp: true\ntheme: {theme}\n---\n\n"
    full_md = front + slide_md

    with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        _run_marp(full_md, ["--html", "--allow-local-files"], output_file=tmp_path)
        with open(tmp_path, "r", encoding="utf-8", errors="replace") as f:
            html_content = f.read()
        return jsonify({"html": html_content, "ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


@app.route("/api/export/pdf", methods=["POST"])
def api_export_pdf():
    """全スライドの Markdown を受け取り、PDF を返す。"""
    data = request.get_json(force=True)
    slides: list[str] = data.get("slides", [])
    theme = data.get("theme", "default")

    combined_md = f"---\nmarp: true\ntheme: {theme}\n---\n\n" + "\n\n---\n\n".join(slides)

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        _run_marp(combined_md, ["--pdf", "--allow-local-files"], output_file=tmp_path)
        return send_file(
            tmp_path,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="slides.pdf",
        )
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


@app.route("/api/export/markdown", methods=["POST"])
def api_export_markdown():
    """全スライドを結合した Markdown テキストを返す。"""
    data = request.get_json(force=True)
    slides: list[str] = data.get("slides", [])
    theme = data.get("theme", "default")

    combined_md = f"---\nmarp: true\ntheme: {theme}\n---\n\n" + "\n\n---\n\n".join(slides)
    return app.response_class(
        combined_md,
        mimetype="text/markdown",
        headers={"Content-Disposition": 'attachment; filename="slides.md"'},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
