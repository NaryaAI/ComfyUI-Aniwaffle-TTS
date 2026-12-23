# Aniwaffle 音声合成

日本語または英語のテキストを、アニメ調のキャラクターボイスで読み上げます。出力は **音声をプレビュー**、**音声を保存** のほか、リップシンクや動画など、音声を受け取るノードにつなげます。

先に **設定 > Aniwaffle** で API キーを登録してください。キーは [aniwaffle.com/app/keys](https://aniwaffle.com/app/keys) で作成できます。

## タグ

テキストにタグを書くと、セリフの演技を指定できます。

**感情**（セリフを囲む）：`<happy>おかえり！</happy>`
ほかに `sad`、`angry`、`afraid`、`disgusted`、`surprised`、`embarrassed`。

**話し方**（セリフを囲む）：`<whispering>こっちだよ。</whispering>`
ほかに `shouting`。

**音**（単独で書く）：`[laughing]`
ほかに `sighing`、`gasping`、`sniffing`、`groaning`、`crying`、`coughing`。

**位置**（セリフを囲む。Waffle Stereo のみ）：`<left:near>ねえ。</left:near>`
ほかに `left:far`、`right:near`、`right:far`、`center`。

**成人向けタグ**：`<aroused>`（感情）、`[panting]` と `[licking]`（音）。有料プラン（Starter は体験回数に上限あり）で、ワークスペース設定の[成人向け音声](https://aniwaffle.com/docs/ja/authentication#adult-audio)を有効にすると使えます。

囲むタグは必ず閉じ、外側から位置、感情、話し方の順に入れ子にします。例：`<left:near><happy><whispering>…</whispering></happy></left:near>`。`[` や `<` をそのまま読ませるには、`\[`、`\<` と書きます。

## 入力

- **ボイス**：内蔵ボイスに続けて、ワークスペースのボイスが並びます。ボイスを追加したら **R** キーで一覧を更新してください。
- **モデル**：*Waffle Mono* はいちばん表情豊かです。*Waffle Mono Flash* はクレジットが半分で、感情は控えめです。*Waffle Stereo* は 2 チャンネルで、位置タグが使えます。Free と Starter は体験回数に上限があります。
- **シード**：別のテイクがほしいときに変更します。Aniwaffle には送信されないため、同じ値でも同じ音声は再現されません。
- **サンプルレート**（詳細設定）：Free と Starter プランは 24000 のみ対応しています。

## クレジット

新しいテイクを生成するたびに、キーのワークスペースのクレジットを使います。ComfyUI は前回の結果を保持するので、このノードを変更せずに再実行してもクレジットは消費されません。

## ボイス

一覧で **(non-commercial)** と付いたボイスの音声は商用利用できません。内蔵ボイスのうち **Kohana**、**Miharu**、**Shiho** は、有料プランで商用利用できます。Free プランは個人利用のみです。

**日本語・女性**：Chinatsu、Kohana、Maki、Miharu、Nagi、Reika、Ritsuka、Shiho、Yukino

**日本語・男性**：Daigo、Gaku、Itsuki、Kenta、Kosei、Naoto、Reiji、Sosuke、Yuma

**英語**：Ellis、Indie、Julian、Poppy

声は [Aniwaffle Studio](https://aniwaffle.com) の **Voices › Explore** で試聴できます。
