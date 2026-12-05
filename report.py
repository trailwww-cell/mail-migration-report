"""Generate a local Markdown report for planned Postfix delivery tests."""
import argparse
import csv
import re
from pathlib import Path


DELIVERY = re.compile(
    r"postfix/(?:smtp|lmtp|local|virtual|error|discard|pipe)\[\d+\]: "
    r"(?P<queue>[A-Za-z0-9]+): to=<(?P<recipient>[^>]+)>, .*?"
    r"relay=(?P<relay>[^,]+), .*?status=(?P<status>[a-z]+)\s*\((?P<detail>.*)\)\s*$"
)


def cell(value):
    return str(value).replace("\n", " ").replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def assess(event, copies):
    inbox = {"": "未確認", "0": "確認時点で0通", "1": "1通確認"}.get(copies, f"{copies}通確認")
    if event is None:
        return "該当ログなし", inbox, "対象サーバー・期間・キューIDを確認"
    status = event["status"]
    detail = event["detail"].lower()
    if status == "bounced":
        if "ptr" in detail or "reverse dns" in detail:
            action = "送信IPの逆引きと正引きを照合"
        elif any(word in detail for word in ("dkim", "spf", "dmarc")):
            action = "応答に記載された送信認証を確認"
        else:
            action = "配送応答を確認"
        return "配送失敗", inbox, action
    if status == "deferred":
        return "一時保留", inbox, "後続の再配送ログを確認"
    if status != "sent":
        return status, inbox, "配送応答を確認"
    if copies == "1":
        action = "確認完了"
    elif copies in ("", "0"):
        action = "受信箱・迷惑メール・転送先を確認"
    else:
        action = "重複したメールのヘッダーと転送設定を照合"
    return "配送処理成功", inbox, action


def render(plan, log):
    latest = {}
    for line in log:
        match = DELIVERY.search(line)
        if match:
            latest[match["queue"], match["recipient"]] = match
    reader = csv.DictReader(plan)
    required = {"route", "queue_id", "recipient", "copies"}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError("CSVには route,queue_id,recipient,copies が必要です")
    rows = []
    for row in reader:
        route, queue, recipient, copies = (row[k].strip() if row[k] is not None else ""
                                           for k in ("route", "queue_id", "recipient", "copies"))
        if not all((route, queue, recipient)) or (copies and not re.fullmatch("0|[1-9][0-9]*", copies)):
            raise ValueError(f"CSV {reader.line_num}行目の経路・ID・宛先・通数を確認してください")
        event = latest.get((queue, recipient))
        status, inbox, action = assess(event, copies)
        evidence = f'{event["relay"]} / {event["detail"]}' if event else "—"
        rows.append(" | ".join(map(cell, (route, recipient, queue, status, inbox, action, evidence))))
    if not rows:
        raise ValueError("テスト経路が未登録です")
    return "\n".join(["# メール移行の疎通確認", "",
                      "経路 | 宛先 | キューID | 配送ログ | 受信箱 | 次の確認 | 配送先 / 応答",
                      "--- | --- | --- | --- | --- | --- | ---", *rows, ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("log", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args()
    try:
        with args.plan.open(encoding="utf-8-sig", newline="") as plan, args.log.open(encoding="utf-8-sig") as log:
            report = render(plan, log)
        if args.output:
            with args.output.open("x", encoding="utf-8") as output:
                output.write(report)
        else:
            print(report)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"{exc}\n")
