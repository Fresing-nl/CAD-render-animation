"""Task 0750: packs the owner's kit -> tasks/0750/kit/FresingAIKit-1.zip (one folder "Fresing AI kit")."""
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(HERE, "..", "kit")
README = """Fresing AI test kit (study 0750)

Three AI models run on this PC (Ollama, local only) and drive Fresing Render's AI tools on the built-in test
models: 30 requests each. Nothing leaves this PC; no account, no key.

1. Install Ollama from https://ollama.com/download (one click through its installer).
2. Double-click "Run AI test.bat". The first time it downloads the three models (about 48 GB).
3. When it is done, results.html opens: copy its grey block into the chat.

Close the black window to stop; start it again to go on where it stopped.
Models (licences read at their source, 16 Dec 2026): Qwen3.8 27B (Apache-2.0), gpt-oss 20B (Apache-2.0),
Mistral Small 3.2 24B (Apache-2.0). Ollama: MIT.
"""
FILES = [(os.path.join(KIT, "Run AI test.bat"), "Run AI test.bat"), (os.path.join(KIT, "kit_run.py"), "kit_run.py")]
FILES += [(os.path.join(HERE, n), n) for n in ("helper.py", "asks.py", "tools_v1.py", "tools_v2.py")]

if __name__ == "__main__":
    out = os.path.join(KIT, "FresingAIKit-1.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for src, name in FILES:
            z.write(src, "Fresing AI kit/" + name)
        z.writestr("Fresing AI kit/README.txt", README.replace("\n", "\r\n"))
    print(out, os.path.getsize(out), "bytes")
