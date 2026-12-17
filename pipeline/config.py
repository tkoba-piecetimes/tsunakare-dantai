# -*- coding: utf-8 -*-
"""サイト全体の設定(1か所に集約)。"""

SITE_BASE = "https://dantai.tunakare.jp/"      # 仮のURL(未取得・未設定)
SITE_NAME = "ツナカレ 学生団体"                  # 仮のサイト名
GA_MEASUREMENT_ID = ""                          # 空ならGA4タグを出さない

# 問い合わせの窓口。DMが届くと社内に通知される公式アカウント
INSTAGRAM_ID = "tunakare_official"
INSTAGRAM_URL = f"https://www.instagram.com/{INSTAGRAM_ID}/"
# Instagram を使っていない人向けのフォーム
CONTACT_URL = "https://media.tunakare.jp/contact/student/"
COMPANY = "株式会社PieceTimes"
# 応募の受け口(既存の募集ページ)
TEAM_URL = "https://piecetimes.jp/recruit/student-team/"
MENTOR_URL = "https://piecetimes.jp/recruit/shukatsu-mentor/"

# 大学のURL用slug(新しい大学が増えたら1行足す。無い場合は連番になる)
UNIVERSITY_SLUGS = {
    "神戸大学": "kobe-u", "デジタルハリウッド大学": "dhu", "奈良女子大学": "nara-wu",
    "金沢大学": "kanazawa-u", "小樽商科大学": "otaru-uc", "京都女子大学": "kyoto-wu",
    "獨協大学": "dokkyo-u", "長崎大学": "nagasaki-u", "活水女子大学": "kwassui-wu",
    "弘前大学": "hirosaki-u", "大阪公立大学": "osaka-metro-u", "流通科学大学": "umds",
    "大阪大学": "osaka-u", "大和大学": "yamato-u", "九州共立大学": "kyushu-kyoritsu-u",
    "静岡大学": "shizuoka-u", "同志社大学": "doshisha-u", "同志社女子大学": "doshisha-wu",
    "名古屋大学": "nagoya-u", "近畿大学": "kindai-u", "東京経済大学": "tokyo-keizai-u",
    "東北大学": "tohoku-u", "日本大学": "nihon-u", "岐阜大学": "gifu-u",
    "関西大学": "kansai-u", "立教大学": "rikkyo-u", "早稲田大学": "waseda-u",
    "京都大学": "kyoto-u", "東京大学": "tokyo-u", "立命館大学": "ritsumeikan-u",
    "一橋大学": "hitotsubashi-u", "中央大学": "chuo-u", "九州大学": "kyushu-u",
    "京都産業大学": "kyoto-su", "信州大学": "shinshu-u", "北海道大学": "hokkaido-u",
    "千葉大学": "chiba-u", "大分大学": "oita-u", "専修大学": "senshu-u",
    "山形大学": "yamagata-u", "岡山大学": "okayama-u", "広島大学": "hiroshima-u",
    "徳島大学": "tokushima-u", "愛媛大学": "ehime-u", "慶應義塾大学": "keio-u",
    "新潟大学": "niigata-u", "明治大学": "meiji-u", "東京外国語大学": "tufs",
    "東京理科大学": "tus", "東京科学大学": "isct", "東京造形大学": "zokei-u",
    "東洋大学": "toyo-u", "横浜国立大学": "ynu", "法政大学": "hosei-u",
    "琉球大学": "ryukyu-u", "筑波大学": "tsukuba-u", "関西学院大学": "kwansei-gakuin-u",
    "青山学院大学": "aoyama-gakuin-u", "香川大学": "kagawa-u", "駒澤大学": "komazawa-u",
    "高知工科大学": "kochi-tech-u", "龍谷大学": "ryukoku-u",
}
OTHER_UNIV = ("インカレ・大学名の記載なし", "other")

# 就活相談バナー(画像)。team/ と keisai/ 以外の本文の終わりに置く
SHUKATSU_BANNER_URL = ("https://shukatsu.tunakare.jp/register?utm_source=dantai"
                       "&utm_medium=banner&utm_campaign=shukatsu_banner_dantai")
SHUKATSU_BANNER_POSITION = "shukatsu_banner_dantai"
SHUKATSU_BANNER_ALT = "PR ツナカレ就活　ガクチカに自信がない大学生へ　ガクチカも自己PRも、無料で相談。　45分・オンライン・日時を選んで予約　無料で就活相談する"
