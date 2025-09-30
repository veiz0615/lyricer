# ─────────────────────────────
# Flask関連（ルーティング・テンプレート・フォーム処理）
# ─────────────────────────────
from flask import Flask, render_template, request, redirect, url_for, session

# ─────────────────────────────
# Genius API関連
# ─────────────────────────────
from genius_api import genius

# ─────────────────────────────
# データベース関連（モデル・操作）
# ─────────────────────────────
from models import db, Song, Favorite

# ─────────────────────────────
# その他のライブラリ
# ─────────────────────────────
import geoip2
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
import os
from dotenv import load_dotenv

load_dotenv()
GENIUS_TOKEN = os.getenv("GENIUS_TOKEN")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///lyricer.db"

# DB初期化
db.init_app(app)

# DB作成（初回のみ）
# モデル定義に基づいてテーブルを作成。既存のテーブルがあれば何もしない。
with app.app_context():
    db.create_all()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/search", methods=["GET"])
def search_form():
    return render_template("search.html")


@app.route("/search/song", methods=["POST"])
def search_song_route():
    query = request.form["query"]

    try:
        raw_results = genius.search(query)
        hits = raw_results["hits"][:10]

        songs = []
        for hit in hits:
            result = hit["result"]
            song_id = result["id"]
            title = result["title"]
            artist_name = result["primary_artist"]["name"]
            songs.append({"id": song_id, "title": title, "artist": artist_name})

        if songs:
            favorited_ids = {fav.song_id for fav in Favorite.query.all()}
            return render_template(
                "results.html", songs=songs, favorited_ids=favorited_ids, song_name=query
            )
        else:
            return render_template("results.html", error="曲が見つかりませんでした")

    except Exception as e:
        return render_template(
            "results.html", error=f"検索中にエラーが発生しました: {e}"
        )

@app.route("/search/artist", methods=["POST"])
def search_artist_route():
    query = request.form["query"]

    try:
        # アーティスト検索（歌詞は取得しない）
        artist_obj = genius.search_artist(query, max_songs=10, get_full_info=False)

        if artist_obj and artist_obj.songs:
            songs = []
            for song in artist_obj.songs:
                song_data = song.to_dict()  # Songオブジェクトを辞書化
                song_id = song_data.get("id")
                title = song_data.get("title")
                artist_name = artist_obj.name

                # IDが取得できた場合のみ追加
                if song_id:
                    songs.append({"id": song_id, "title": title, "artist": artist_name})

            if songs:
                favorited_ids = {fav.song_id for fav in Favorite.query.all()}
                return render_template(
                    "results.html", songs=songs, favorited_ids=favorited_ids, artist_name=artist_name
                )
            else:
                return render_template("results.html", error="楽曲が見つかりませんでした")

        else:
            return render_template("results.html", error="アーティストが見つかりませんでした")

    except Exception as e:
        return render_template("results.html", error=f"検索中にエラーが発生しました: {e}")


@app.route("/lyrics/<int:song_id>")
def lyrics(song_id):
    try:
        song_data = genius.song(song_id)["song"]
        title = song_data["title"]
        artist = song_data["primary_artist"]["name"]
        lyrics_text = genius.lyrics(song_id)

        if not lyrics_text:
            raise ValueError("歌詞が取得できませんでした")

        song = {"id": song_id, "title": title, "artist": artist, "lyrics": lyrics_text}

        # ここでお気に入りID一覧を取得（例：セッションやDBから）
        favorited_ids = [fav.song_id for fav in Favorite.query.all()]

        return render_template("lyrics.html", song=song, favorited_ids=favorited_ids)
    except Exception as e:
        return render_template(
            "lyrics.html", error=f"歌詞の取得中にエラーが発生しました: {e}"
        )


@app.route("/favorite", methods=["POST"])
def add_favorite():
    # フォームから song_id を取得
    song_id = request.form.get("song_id")

    # IPアドレスを取得（本番環境では X-Forwarded-For を使うことも）
    ip = request.remote_addr

    # GeoIPデータベースを使ってタイムゾーンを取得
    try:
        reader = geoip2.database.Reader("GeoLite2-City.mmdb")
        response = reader.city(ip)
        timezone_str = response.location.time_zone
        print(f"取得したタイムゾーン: {timezone_str}")
        tz = ZoneInfo(timezone_str)
    except:
        print("タイムゾーン取得失敗、JSTにフォールバック")
        JST = timezone(timedelta(hours=9))
        tz = JST

    # UTC時刻で記録（ZoneInfoを使わない）
    local_time = datetime.now(tz)

    # Genius APIから曲情報を取得
    song_data = genius.song(int(song_id))["song"]
    title = song_data["title"]
    artist = song_data["primary_artist"]["name"]

    # SongがDBに存在しない場合は追加
    song = Song.query.get(song_id)
    if not song:
        song = Song(id=song_id, title=title, artist=artist)
        db.session.add(song)

    # お気に入りをDBに保存
    favorite = Favorite(song_id=song_id, added_at=local_time)
    db.session.add(favorite)
    db.session.commit()

    # 完了後はお気に入り一覧へリダイレクト
    return redirect(url_for("favorites"))

@app.route("/favorites")
def favorites():
    # DBからすべてのお気に入りを取得（新しい順に並べる）
    favorite_list = Favorite.query.order_by(Favorite.added_at.desc()).all()

    return render_template("favorites.html", favorites=favorite_list)

@app.route("/remove/<int:song_id>",methods=["POST"])
def remove(song_id):
    # 該当するお気に入りをDBから取得
    favorite = Favorite.query.filter_by(song_id=song_id).first()

    if favorite:
        # 見つかった場合は削除してコミット
        db.session.delete(favorite)
        db.session.commit()

    # 見つからなかった場合も含めて、お気に入り一覧に戻る
    return redirect(url_for("favorites"))


# エラーハンドラー
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
