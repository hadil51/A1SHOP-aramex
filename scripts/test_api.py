import json
import urllib.request
from pathlib import Path

print(urllib.request.urlopen("http://127.0.0.1:8000/health").read())

boundary = "----bound"
path = Path(__file__).resolve().parent.parent / "fixtures" / "ManifestA4Customized2.pdf"
data = path.read_bytes()
body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="file"; filename="m.pdf"\r\n'
    f"Content-Type: application/pdf\r\n\r\n"
).encode() + data + f"\r\n--{boundary}--\r\n".encode()

req = urllib.request.Request(
    "http://127.0.0.1:8000/manifests/preview",
    data=body,
    headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
)
resp = json.loads(urllib.request.urlopen(req).read())
print("rows", resp["parsed_row_count"])
wrapped = next(r for r in resp["rows"] if r["shipment_no"] == "46977737380")
print("wrapped receiver:", wrapped["receiver_name"])
