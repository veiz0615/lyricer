from flask_sqlalchemy import SQLAlchemy

# SQLAlchemyのインスタンスを作成
db = SQLAlchemy()

# 曲情報を管理するモデル
class Song(db.Model):
    id = db.Column(db.Integer, primary_key=True)  # 一意のID
    title = db.Column(db.String(200), nullable=False)  # 曲名
    artist = db.Column(db.String(200), nullable=False)  # アーティスト名
    lyrics = db.Column(db.Text, nullable=True)  # 歌詞（必要に応じて）
    genius_url = db.Column(db.String(300), nullable=True)  # GeniusのURL

    def __repr__(self):
        return f"<Song {self.title} by {self.artist}>"

# お気に入り登録を管理するモデル
class Favorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)  # 一意のID
    song_id = db.Column(db.Integer, db.ForeignKey('song.id'), nullable=False)  # 曲との関連
    added_at = db.Column(db.DateTime, nullable=False)  # 登録日時

    # 関連付け：お気に入りから曲情報にアクセスできるように
    song = db.relationship('Song', backref=db.backref('favorites', lazy=True))

    def __repr__(self):
        return f"<Favorite {self.song.title} added on {self.added_at}>"
