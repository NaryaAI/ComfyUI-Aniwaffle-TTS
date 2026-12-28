# ComfyUI 用 Aniwaffle TTS

[English](README.md) · 日本語

[Aniwaffle](https://aniwaffle.com?utm_source=github&utm_medium=referral&utm_campaign=integration-comfyui-ja) の API を使って、ComfyUI のワークフローでアニメ調のキャラクターボイスを生成するカスタムノードです。日本語と英語に対応しています。1 つのノードでテキストを ComfyUI の音声に変換し、プレビューや保存のほか、リップシンクや動画のノードにもつなげます。テキストにタグを書くと、感情、ささやき、笑い声、ステレオでの声の位置を指定できます。

![2 人の会話：2 つの Aniwaffle ノードを Concatenate Audio でつないだワークフロー](docs/two-characters.jpg)

音声は Aniwaffle のサーバーで生成するため、GPU もモデルのダウンロードも不要です。利用には Aniwaffle の API キーが必要で、そのワークスペースのクレジットを使います。

## インストール

ComfyUI Manager で **Aniwaffle TTS** を検索してインストールします。または、このリポジトリをクローンします。

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/NaryaAI/ComfyUI-Aniwaffle-TTS
```

ComfyUI を再起動してください。Python パッケージの追加は不要です。ComfyUI 0.16.0 以降が必要です（0.16.0、0.47.0、0.49.0 で動作を確認済み）。

## API キーを登録する

1. Aniwaffle で [API キーを作成](https://aniwaffle.com/app/keys?utm_source=github&utm_medium=referral&utm_campaign=integration-comfyui-ja)します。
2. ComfyUI の **設定 > Aniwaffle** にキーを貼り付け、**Save** を押します。キーを確認したあと、ワークスペースのボイスが読み込まれます。

ComfyUI を起動する前に環境変数 `ANIWAFFLE_API_KEY` を設定する方法もあります。その場合は、保存済みのキーより優先されます。

## 使い方

**Aniwaffle 音声合成**（Aniwaffle Text to Speech、`audio/Aniwaffle` にあります）を追加します。**テンプレート** の一覧にある、このフォルダ名（`aniwaffle-tts` または `ComfyUI-Aniwaffle-TTS`）のカテゴリーから、サンプルのワークフローも開けます。

| 入力 | 説明 |
| --- | --- |
| テキスト | 読み上げるテキスト。[タグ](#タグ)も使えます。Free プランは 500 文字、有料プランは 20,000 文字まで。 |
| ボイス | 内蔵ボイスに続けて、ワークスペースのボイスが並びます。**R** キーで一覧を更新します。 |
| モデル | **Waffle Mono**：いちばん表情豊か。**Waffle Mono Flash**：クレジットは半分で、感情は控えめ。**Waffle Stereo**：2 チャンネルで、位置タグが使えます。 |
| シード | 別のテイクがほしいときに変更します。Aniwaffle には送信されないため、同じ値でも同じ音声は再現されません。 |
| サンプルレート | 詳細設定にあります。24000、44100、48000 から選べます。 |

ComfyUI は前回の結果を保持します。再実行でクレジットを使うのは、変更した Aniwaffle ノードだけです。会話を作るときは、セリフごとにノードを分け、**Concatenate Audio** でつなぐのがおすすめです。

### タグ

```text
<happy>おかえり！</happy> [laughing] <whispering>ずっと待ってたんだよ。</whispering>
```

- 感情（セリフを囲む）：`<happy>`、`<sad>`、`<angry>`、`<afraid>`、`<disgusted>`、`<surprised>`、`<embarrassed>`
- 話し方（セリフを囲む）：`<whispering>`、`<shouting>`
- 音（単独で書く）：`[sighing]`、`[gasping]`、`[sniffing]`、`[laughing]`、`[groaning]`、`[crying]`、`[coughing]`
- 位置（セリフを囲む。Waffle Stereo のみ）：`<center>`、`<left:near>`、`<left:far>`、`<right:near>`、`<right:far>`

外側から位置、感情、話し方の順に入れ子にします。詳しくは[タグのガイド](https://aniwaffle.com/docs/ja/emotion-tags?utm_source=github&utm_medium=referral&utm_campaign=integration-comfyui-ja)をご覧ください。

### 商用利用

一覧で **(non-commercial)** と付いたボイスの音声は商用利用できません。内蔵ボイスのうち Kohana、Miharu、Shiho は、有料プランで商用利用できます。Free プランは個人利用のみです。詳しくは[料金と利用上限](https://aniwaffle.com/docs/ja/api-reference?utm_source=github&utm_medium=referral&utm_campaign=integration-comfyui-ja#billing)をご覧ください。

## キーとテキストの扱い

- API キーはワークフローに含まれません。ワークフローのファイルや、画像・動画・音声のメタデータにも残りません。
- 設定画面で保存したキーは、ComfyUI の `user/__aniwaffle` フォルダに平文で保存されます。ComfyUI はこのフォルダを HTTP で公開しません。設定画面ではキーの変更と削除ができますが、キーの内容は表示されません。あなたの ComfyUI を開ける人は、誰でもこのキーで音声を生成できます。
- ノードは、テキスト、ボイス ID、モデル、音声形式、API キーを `aniwaffle.com` に送信します。生成した音声は、Aniwaffle のワークスペースの履歴に残ることがあります。
- 音声合成を依頼するとき、ノードは `X-Aniwaffle-Client` ヘッダーにツール名とバージョン（例：`comfyui/0.1.3`）を入れます。Aniwaffle はこの情報を連携機能の利用状況の集計に使います。このヘッダーに個人を識別する情報は含まれません。ワークスペースは従来どおり API キーで識別されます。ボイス一覧の取得、進捗の確認、音声のダウンロードにはこのヘッダーを付けません。
- Aniwaffle へのリンクには、登録経路を集計するためのパラメーターが含まれます。ノードが集計専用の通信を行うことはありません。

## うまく動かないときは

| 症状 | 対処 |
| --- | --- |
| API キーがないと表示される | **設定 > Aniwaffle** で登録してください。 |
| 追加したボイスが一覧に出ない | ComfyUI で **R** キーを押してください。 |
| 「… is not a Waffle tag」と表示される | タグを修正してください。記号をそのまま読ませるには `\[`、`\<` と書きます。 |
| キャンセルしても、今のセリフが終わるまで止まらない | ComfyUI 0.48 と 0.49 の不具合です（[修正が進行中](https://github.com/Comfy-Org/ComfyUI/pull/18547)）。 |

キャンセルするとワークフローは止まりますが、送信済みのリクエストはクレジットを消費することがあります。

## ライセンス

BSD-2-Clause。[LICENSE](LICENSE) をご覧ください。Aniwaffle チームが開発しています。
