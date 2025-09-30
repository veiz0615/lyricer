import lyricsgenius
import os
from dotenv import load_dotenv

load_dotenv()
GENIUS_TOKEN = os.getenv("GENIUS_TOKEN")
genius = lyricsgenius.Genius(GENIUS_TOKEN)

def search_song(title, artist=None):
    song = genius.search_song(title, artist)
    if song:
        return {
            "title": song.title,
            "artist": song.artist,
            "lyrics": song.lyrics
        }
    return None
