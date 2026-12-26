import os
import random
import requests
from dotenv import load_dotenv


class AssetManager:
    def __init__(self):
        load_dotenv()
        # Accepts either PIXABAY_API_KEY or PEXELS_API_KEY so existing workflows work without edits
        self.api_key = os.getenv("PIXABAY_API_KEY") or os.getenv("PEXELS_API_KEY")
        if not self.api_key:
            raise RuntimeError("PIXABAY_API_KEY (or PEXELS_API_KEY) is not set.")
        self.base_url = "https://pixabay.com/api/videos/"
        self.assets_dir = os.path.join(os.getcwd(), "assets", "video_clips")
        os.makedirs(self.assets_dir, exist_ok=True)

    def search_video(self, query, duration_min=4, _depth=0):
        """
        Searches Pixabay for a stock video matching the query.
        Returns the download URL or None.
        """
        print(f"   🔍 Searching Pixabay for: '{query}'...")
        params = {
            "key": self.api_key,
            "q": query[:100],
            "per_page": 5,
            "safesearch": "true",
        }
        try:
            response = requests.get(self.base_url, params=params, timeout=15)
            if response.status_code != 200:
                print(f"      ⚠️ Pixabay API Error: {response.status_code}")
                return None

            hits = response.json().get("hits", [])
            if not hits:
                if _depth == 0 and " " in query:
                    simple_query = query.split()[-1]
                    print(f"      ⚠️ No results. Retrying with '{simple_query}'...")
                    return self.search_video(simple_query, duration_min, _depth=1)
                if _depth < 2 and query != "abstract":
                    return self.search_video("abstract", duration_min, _depth=2)
                return None

            valid_videos = [v for v in hits if v.get("duration", 0) >= duration_min] or hits
            selected = random.choice(valid_videos)
            videos = selected.get("videos", {})
            for quality in ("medium", "large", "small", "tiny"):
                url = videos.get(quality, {}).get("url")
                if url:
                    return url
            return None
        except Exception as e:
            print(f"      ❌ Error searching Pixabay: {e}")
            return None

    def download_video(self, url, filename):
        save_path = os.path.join(self.assets_dir, filename)
        if os.path.exists(save_path):
            return save_path
        try:
            with requests.get(url, stream=True, timeout=25) as r:
                r.raise_for_status()
                with open(save_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            return save_path
        except Exception as e:
            print(f"      ❌ Error downloading {filename}: {e}")
            return None

    def get_videos(self, script_data):
        print("🎥 Starting Double-Feature Video Download (Pixabay)...")
        video_pairs = []

        for scene in script_data:
            scene_id = scene["id"]
            query_a = scene.get("visual_1", scene.get("keywords", "abstract"))
            query_b = scene.get("visual_2", query_a)

            url_a = self.search_video(query_a)
            path_a = self.download_video(url_a, f"scene_{scene_id}_a.mp4") if url_a else None

            url_b = self.search_video(query_b)
            path_b = self.download_video(url_b, f"scene_{scene_id}_b.mp4") if url_b else None

            if not path_a and path_b:
                path_a = path_b
            if not path_b and path_a:
                path_b = path_a

            if path_a and path_b:
                video_pairs.append((path_a, path_b))
                print(f"   ✅ Scene {scene_id} Ready (A + B).")
            else:
                print(f"   ❌ Scene {scene_id} Completely Failed.")
                video_pairs.append(None)

        return video_pairs
