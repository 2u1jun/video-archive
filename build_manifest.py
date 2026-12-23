#!/usr/bin/env python3
"""
rclone으로 구글 드라이브 6개 계정의 chunker 조각 파일 목록을 읽어
정적 웹페이지용 manifest.json을 생성하는 스크립트.

사용 예시:
  python3 build_manifest.py \
    --api-key "YOUR_RESTRICTED_GOOGLE_DRIVE_API_KEY" \
    --title "내 영상 아카이브" \
    gdrive1:videos gdrive2:videos gdrive3:videos gdrive4:videos gdrive5:videos gdrive6:videos
"""

import argparse
import json
import re
import subprocess
import sys
from collections import defaultdict

CHUNK_PATTERN = re.compile(r"^(?P<base>.+?)\.rclone_chunk\.(?P<num>\d+)$")


def run_rclone_lsjson(remote: str) -> list[dict]:
    cmd = ["rclone", "lsjson", "-R", "--files-only", remote]
    print(f"[조회 중] {' '.join(cmd)}")
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def main():
    parser = argparse.ArgumentParser(
        description="rclone 구글 드라이브 리모트에서 manifest.json을 생성합니다."
    )
    parser.add_argument("remotes", nargs="+", help="예: gdrive1:videos gdrive2:videos ...")
    parser.add_argument("--api-key", required=True, help="도메인 제한된 Google Drive API 키")
    parser.add_argument("--title", default="Video Archive", help="웹페이지 제목")
    parser.add_argument("--output", default="manifest.json", help="출력 파일명")
    args = parser.parse_args()

    grouped = defaultdict(list)

    for remote in args.remotes:
        try:
            items = run_rclone_lsjson(remote)
        except subprocess.CalledProcessError as e:
            print(f"[오류] {remote} 조회 실패:\n{e.stderr}", file=sys.stderr)
            sys.exit(1)

        for item in items:
            path = item.get("Path") or item.get("Name")
            file_id = item.get("ID")
            size = int(item.get("Size", 0))
            if not path or not file_id:
                continue

            match = CHUNK_PATTERN.match(path)
            if match:
                base_name = match.group("base")
                chunk_num = int(match.group("num"))
                grouped[base_name].append({
                    "num": chunk_num,
                    "id": file_id,
                    "size": size,
                })
            elif path.endswith(".rclone_chunk.metadata") or path.endswith(".rclone_chunk.json"):
                continue
            else:
                grouped[path].append({
                    "num": 1,
                    "id": file_id,
                    "size": size,
                })

    files = []
    for base_name in sorted(grouped.keys()):
        chunks = sorted(grouped[base_name], key=lambda c: c["num"])
        total_size = sum(c["size"] for c in chunks)
        files.append({
            "name": base_name,
            "size": total_size,
            "chunks": [{"id": c["id"], "size": c["size"]} for c in chunks],
        })

    manifest = {
        "title": args.title,
        "apiKey": args.api_key.strip(),
        "files": files,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\n완료! {len(files)}개 파일 -> {args.output} 저장됨")


if __name__ == "__main__":
    main()
