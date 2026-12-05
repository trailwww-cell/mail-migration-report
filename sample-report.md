# メール移行の疎通確認

経路 | 宛先 | キューID | 配送ログ | 受信箱 | 次の確認 | 配送先 / 応答
--- | --- | --- | --- | --- | --- | ---
新→旧 | old@example.org | A0001 | 配送処理成功 | 1通確認 | 確認完了 | old.example.org[192.0.2.1]:25 / 250 accepted
新→社外 | out@example.net | A0001 | 配送失敗 | 未確認 | 応答に記載された送信認証を確認 | mx.example.net[192.0.2.2]:25 / 550 5.7.26 SPF and DKIM did not pass
旧→社外転送 | out@example.net | A0002 | 配送失敗 | 未確認 | 送信IPの逆引きと正引きを照合 | mx.example.net[192.0.2.2]:25 / 550 5.7.25 PTR record missing
新→新 | new@example.org | A0003 | 配送処理成功 | 2通確認 | 重複したメールのヘッダーと転送設定を照合 | unix:private/dovecot-lmtp / 250 saved
旧→新 | new@example.org | A0004 | 該当ログなし | 未確認 | 対象サーバー・期間・キューIDを確認 | —
新→社外再試行 | out@example.net | A0005 | 配送処理成功 | 未確認 | 受信箱・迷惑メール・転送先を確認 | mx.example.net[192.0.2.2]:25 / 250 accepted
