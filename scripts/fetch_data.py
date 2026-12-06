"""Fetch the full licensed AmesHousing 0.0.4 package and export its raw table to CSV."""

from pathlib import Path
from urllib.request import urlopen
from datetime import datetime, timezone
import hashlib
import json
import tarfile
import io

ROOT = Path(__file__).resolve().parents[1]
URL = "https://cran.r-project.org/src/contrib/AmesHousing_0.0.4.tar.gz"


def fetch():
    import pyreadr

    raw = ROOT / "data/raw"
    raw.mkdir(parents=True, exist_ok=True)
    archive = urlopen(URL, timeout=40).read()
    (raw / "AmesHousing_0.0.4.tar.gz").write_bytes(archive)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        for suffix, out in [
            ("data/ames_raw.rda", "ames_raw.rda"),
            ("DESCRIPTION", "SOURCE_DESCRIPTION.txt"),
            ("man/ames_raw.Rd", "SOURCE_DICTIONARY.Rd"),
        ]:
            member = next(m for m in tar.getmembers() if m.name.endswith("/" + suffix))
            (raw / out).write_bytes(tar.extractfile(member).read())
    table = pyreadr.read_r(str(raw / "ames_raw.rda"))["ames_raw"]
    table.to_csv(raw / "AmesHousing.csv", index=False)
    desc = (raw / "SOURCE_DESCRIPTION.txt").read_text()
    assert "License: GPL-2" in desc
    license_url = "https://www.gnu.org/licenses/old-licenses/gpl-2.0.txt"
    try:
        (raw / "SOURCE_GPL-2.txt").write_bytes(urlopen(license_url, timeout=15).read())
    except OSError:
        local = Path("/usr/share/common-licenses/GPL-2")
        if local.exists():
            (raw / "SOURCE_GPL-2.txt").write_bytes(local.read_bytes())
        else:
            (raw / "SOURCE_GPL-2.txt").write_text(
                "Source package declares GPL-2. Full license: " + license_url + "\n"
            )
    manifest = {
        "source_url": URL,
        "source_page": "https://cran.r-project.org/package=AmesHousing",
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "package_version": "0.0.4",
        "dataset_object": "ames_raw",
        "license": (
            "GPL-2, as declared by the accepted source package, which includes raw data"
        ),
        "license_url": license_url,
        "rows": len(table),
        "columns": len(table.columns),
        "files": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in raw.iterdir()
            if p.is_file()
        },
    }
    (raw / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        json.dumps(
            {
                "rows": len(table),
                "columns": len(table.columns),
                "source": URL,
                "license": "GPL-2",
            }
        )
    )


if __name__ == "__main__":
    fetch()
