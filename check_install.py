"""Compare identical offline briefs across the native and Compose installations."""
import io
from zipfile import ZipFile
import httpx


def verify(origin):
    brief = {"topic": "Rain", "mode": "YouTube script", "audience": "Students",
             "length": "100", "provider": "Local"}
    with httpx.Client(base_url=origin, headers={"Origin": origin}, trust_env=False, timeout=30) as client:
        assert "ContentForge" in client.get("/").raise_for_status().text
        for asset in ("memory.js","source_review.js","studio.js","style.css","transcripts.js","sea.svg"):
            client.get("/"+asset).raise_for_status()
        assert client.get("/.env").status_code == 404
        assert client.post("/api",json={},headers={"Origin":"https://example.org"}).status_code == 403
        def submit(action):
            return client.post("/api",json={"brief":brief,"action":action}).raise_for_status()
        result = submit("write").json()
        assert not result["questions"] and "# Opening" in result["body"]
        brief["body"] = result["body"]
        report = submit("check").json()
        assert report["words"] == result["report"]["words"] > 0
        with ZipFile(io.BytesIO(submit("export").content)) as doc:
            assert b"Opening" in doc.read("word/document.xml")
        return result


if __name__ == "__main__":
    native = verify("http://127.0.0.1:8765")
    container = verify("http://127.0.0.1:8766")
    assert native == container
    print("Native and container offline workflow match.")
