"""
KIPRIS Plus - IPC 분류 기반 출원번호 수집 스크립트

사용 예:
    python fetch_apps_by_ipc.py --ipc G06N --from 20230101 --to 20231231 --out apps_G06N_2023.csv
    python fetch_apps_by_ipc.py --ipc H04L --from 20240101 --to 20240630 --out apps_H04L_2024H1.csv --include-utility

환경변수 KIPRIS_API_KEY 로 키를 주입합니다 (.env 파일 사용 가능, .env.example 참고).
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

URL = "http://plus.kipris.or.kr/kipo-api/kipi/patUtiModInfoSearchSevice/getAdvancedSearch"

ITEM_FIELDS = [
    "applicationNumber",
    "inventionTitle",
    "applicantName",
    "inventorName",
    "applicationDate",
    "registerStatus",
    "ipcNumber",
    "openNumber",
    "openDate",
    "registerNumber",
    "registerDate",
    "astrtCont",
]


def fetch_page(api_key: str, ipc: str, date_range: str, page: int,
               rows: int = 500, patent: bool = True, utility: bool = False) -> ET.Element:
    params = {
        "ipcNumber": ipc,
        "applicationDate": date_range,
        "patent": "true" if patent else "false",
        "utility": "true" if utility else "false",
        "numOfRows": rows,
        "pageNo": page,
        "ServiceKey": api_key,
    }
    resp = requests.get(URL, params=params, timeout=60)
    resp.raise_for_status()
    return ET.fromstring(resp.content)


def parse_total(root: ET.Element) -> int:
    txt = root.findtext(".//totalCount")
    if txt is None:
        return 0
    try:
        return int(txt.strip())
    except ValueError:
        return 0


def parse_result_code(root: ET.Element) -> tuple[str, str]:
    code = root.findtext(".//resultCode") or ""
    msg = root.findtext(".//resultMsg") or ""
    return code.strip(), msg.strip()


def collect(api_key: str, ipc: str, date_range: str, out_csv: Path,
            patent: bool, utility: bool, rows: int, sleep_sec: float) -> None:
    print(f"[INFO] IPC={ipc} date={date_range} patent={patent} utility={utility}")

    first = fetch_page(api_key, ipc, date_range, page=1, rows=rows,
                       patent=patent, utility=utility)
    code, msg = parse_result_code(first)
    if code and code not in ("00", "0"):
        print(f"[ERROR] API resultCode={code} msg={msg}", file=sys.stderr)
        sys.exit(2)

    total = parse_total(first)
    if total == 0:
        print("[WARN] totalCount = 0. 결과가 없습니다.")
        return

    pages = math.ceil(total / rows)
    print(f"[INFO] totalCount={total} pages={pages}")
    if total >= 10000:
        print("[WARN] 결과가 매우 많습니다. KIPRIS는 한 검색당 상한이 있어 뒷페이지가 잘릴 수 있습니다.")
        print("        기간을 더 좁게 쪼개서 여러 번 실행하는 것을 권장합니다.")

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["query_ipc", "query_date_range", *ITEM_FIELDS])

        written = 0
        for page in range(1, pages + 1):
            root = first if page == 1 else fetch_page(
                api_key, ipc, date_range, page=page, rows=rows,
                patent=patent, utility=utility,
            )
            items = root.findall(".//item")
            if not items:
                print(f"[INFO] page {page}: 빈 페이지. 중단합니다.")
                break

            for item in items:
                row = [ipc, date_range] + [
                    (item.findtext(tag) or "").strip() for tag in ITEM_FIELDS
                ]
                writer.writerow(row)
                written += 1

            print(f"[INFO] page {page}/{pages} fetched (items={len(items)}, total written={written})")
            if page < pages:
                time.sleep(sleep_sec)

    print(f"[DONE] {written} rows -> {out_csv}")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="KIPRIS Plus IPC 기반 출원번호 수집")
    p.add_argument("--ipc", required=True, help="IPC 분류코드 (예: G06N, H04L, A61K31/00)")
    p.add_argument("--from", dest="date_from", required=True, help="출원일 시작 YYYYMMDD")
    p.add_argument("--to", dest="date_to", required=True, help="출원일 종료 YYYYMMDD")
    p.add_argument("--out", required=True, help="저장할 CSV 경로")
    p.add_argument("--api-key", default=os.environ.get("KIPRIS_API_KEY"),
                   help="KIPRIS Plus API 키 (기본: 환경변수 KIPRIS_API_KEY)")
    p.add_argument("--rows", type=int, default=500, help="페이지당 건수 (최대 500)")
    p.add_argument("--sleep", type=float, default=0.3, help="페이지 간 대기 초")
    p.add_argument("--no-patent", action="store_true", help="특허 제외")
    p.add_argument("--include-utility", action="store_true", help="실용신안 포함")
    return p.parse_args()


def main() -> None:
    args = parse_args()
    if not args.api_key:
        print("[ERROR] KIPRIS API 키가 없습니다. --api-key 또는 환경변수 KIPRIS_API_KEY를 설정하세요.",
              file=sys.stderr)
        sys.exit(1)
    date_range = f"{args.date_from}~{args.date_to}"
    collect(
        api_key=args.api_key,
        ipc=args.ipc,
        date_range=date_range,
        out_csv=Path(args.out),
        patent=not args.no_patent,
        utility=args.include_utility,
        rows=args.rows,
        sleep_sec=args.sleep,
    )


if __name__ == "__main__":
    main()
