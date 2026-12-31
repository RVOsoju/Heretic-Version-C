"""Upload pre-label zips -> Roboflow (SDK chinh thuc).
Key: env ROBOFLOW_API_KEY (local-only, KHONG commit).
"""
import glob
import os

import roboflow

KEY = os.environ["ROBOFLOW_API_KEY"]
WS = "heretic"
PROJECT = "k2-combat-labeling"


def main():
    files = sorted(glob.glob("assets/*-roboflow.zip"))
    print(f"{len(files)} zips -> {WS}/{PROJECT}")
    rf = roboflow.Roboflow(api_key=KEY)
    project = rf.workspace(WS).project(PROJECT)
    for f in files:
        name = os.path.basename(f).replace("-roboflow.zip", "")
        print(name, project.dataset().upload(f, name=name).status_code)


if __name__ == "__main__":
    main()
