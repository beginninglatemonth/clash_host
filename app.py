import os
import datetime
from flask import (
    Flask,
    request,
    render_template,
    url_for,
    send_from_directory,
    abort,
    jsonify,
)
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
import qrcode
import io
import base64
import secrets

# ---------- Config ----------
UPLOAD_FOLDER = "./data"
ALLOWED_EXT = {".yml", ".yaml", ".txt", ".conf"}
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2 MB, 可调整
APP_HOST = "0.0.0.0"
APP_PORT = 5000
FORMAT = "%Y-%m-%d %H:%M:%S"
# ----------------------------

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
app.secret_key = "replace-with-your-own-secret-if-needed"


# app.config["MAX_CONTENT_LENGTH"] 错误
@app.errorhandler(RequestEntityTooLarge)
def handle_large_file(error):
    response = jsonify(
        {
            "ok": False,
            "msg": f"文件太大，最大允许 {app.config['MAX_CONTENT_LENGTH'] / (1024*1024):.0f} MB",
        }
    )

    return response


# ---------- Helpers ----------
def json_redirect(ok, msg):
    # resp = jsonify({"ok": ok, "msg": msg})
    resp = {"ok": ok, "msg": msg}
    return resp


def file_validator(files):
    if "file" not in files:
        return json_redirect(False, "未选择文件")
    file = files["file"]
    filename = file.filename
    if filename == "" or not "." in filename:
        return json_redirect(False, "文件错误，重新上传")
    _, _, ext = filename.rpartition(".")
    # lower() 全部转为小写
    if not (f".{ext.lower()}" in ALLOWED_EXT):
        return json_redirect(
            False, f"不支持的文件类型，仅允许: {', '.join(ALLOWED_EXT)}"
        )
    return None


def random_id(length=6):  # 可调长度
    """生成 length 位随机短 ID"""
    return secrets.token_hex((length + 1) // 2)[:length]


def save_upload(file_storage, filename_override=None):
    _, ext = os.path.splitext(file_storage.filename.lower())
    if filename_override:
        # 覆盖编辑时保留原文件名
        filename = filename_override
    else:
        # 新上传，则生成随机短ID文件名
        rid = random_id(6)
        filename = f"{rid}{ext}"
    dest = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file_storage.save(dest)
    return filename


def list_files():
    files = []
    for fname in sorted(os.listdir(UPLOAD_FOLDER)):
        path = os.path.join(UPLOAD_FOLDER, fname)
        if os.path.isfile(path):
            size = os.path.getsize(path)
            files.append(
                {
                    "name": fname,
                    "size": size,
                    "last_modified": datetime.datetime.fromtimestamp(
                        os.path.getmtime(path)
                    ).strftime(FORMAT),
                    "raw_url": url_for("raw_file", filename=fname, _external=True),
                    "download_url": url_for(
                        "download_file", filename=fname, _external=True
                    ),
                    "info_url": url_for("info_file", filename=fname),
                    "qr_url": url_for("qr_image", filename=fname, _external=True),
                }
            )
    return files


def generate_qr_dataurl(raw_url):
    qr = qrcode.QRCode(box_size=4, border=2)
    qr.add_data(raw_url)
    qr.make(fit=True)
    img = qr.make_image()
    bio = io.BytesIO()
    img.save(bio, format="PNG")
    bio.seek(0)
    b64 = base64.b64encode(bio.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


# ---------- Routes ----------
@app.route("/")
def index():
    files = list_files()
    return render_template("index.html", files=files)


@app.route("/info/<filename>", methods=["GET"])
def info_file(filename):
    # secure_filename 过滤并规范化文件名，避免脚本攻击
    safe = secure_filename(filename)
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], safe)
    if not os.path.exists(file_path):
        abort(404)
    raw_url = url_for("raw_file", filename=safe, _external=True)
    qr_data = generate_qr_dataurl(raw_url)
    return render_template(
        "Information.html", filename=safe, raw_url=raw_url, qr_data=qr_data
    )


@app.route("/raw/<path:filename>")
def raw_file(filename):
    safe = secure_filename(filename)
    path = os.path.join(app.config["UPLOAD_FOLDER"], safe)
    if not os.path.exists(path):
        abort(404)
    # 返回纯文本
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        safe,
        mimetype="text/plain; charset=utf-8",
        as_attachment=False,
    )


@app.route("/download/<path:filename>")
def download_file(filename):
    safe = secure_filename(filename)
    path = os.path.join(app.config["UPLOAD_FOLDER"], safe)
    if not os.path.exists(path):
        abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], safe, as_attachment=True)


@app.route("/qr/<path:filename>")
def qr_image(filename):
    safe = secure_filename(filename)
    raw_url = url_for("raw_file", filename=safe, _external=True)
    img_data = generate_qr_dataurl(raw_url)
    # 返回 dataurl 的纯 png
    header, b64 = img_data.split(",", 1)
    return base64.b64decode(b64), 200, {"Content-Type": "image/png"}


# ---------- Routes api ----------
# API列表
@app.route("/api/list")
def api_list():
    return jsonify(list_files())


@app.route("/upload", methods=["POST"])
def upload():
    files = request.files
    v = file_validator(files)
    if v:
        return jsonify(v)
    f = files["file"]
    try:
        name = save_upload(f)
        return jsonify(json_redirect(True, f"上传成功: {name}"))
    except Exception as e:
        return jsonify(json_redirect(False, f"{f.filename}上传失败"))


@app.route("/delete/<filename>", methods=["POST"])
def delete_file(filename):
    safe = secure_filename(filename)
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], safe)
    if not os.path.exists(file_path):
        return jsonify(json_redirect(False, f"要删除的 {filename}文件不存在"))

    try:
        os.remove(file_path)
        return jsonify(json_redirect(True, f"文件删除成功: {safe}"))
    except Exception as e:
        return jsonify(json_redirect(False, f"{filename} 文件删除失败"))


@app.route("/edit/<filename>", methods=["POST"])
def edit_file(filename):
    safe = secure_filename(filename)
    # POST -> 覆盖上传
    # 检查文件是否存在
    file_path = os.path.join(app.config["UPLOAD_FOLDER"], safe)
    if not os.path.exists(file_path):
        return jsonify(json_redirect(False, f"要覆盖的 {filename} 文件不存在"))
    files = request.files
    v = file_validator(files)
    if v:
        return jsonify(v)
    file = files["file"]
    try:
        name = save_upload(file, filename_override=safe)
        return jsonify(json_redirect(True, f"{name} 文件覆盖成功"))
    except Exception as e:
        return jsonify(json_redirect(False, f"{file.filename}覆盖{filename}失败"))


# ---------- run ----------
if __name__ == "__main__":
    # app.run(host=APP_HOST, port=APP_PORT, debug=True, use_reloader=True)
    app.run(host=APP_HOST, port=APP_PORT)
