import os
import urllib.request
import urllib.error
import json
import datetime
from dotenv import load_dotenv

load_dotenv()

def connect_hacker_news():
    """
    Connect to the Hacker News API and retrieve the raw response.
    """
    api_url = os.getenv("HACKER_NEWS_API_URL")
    if not api_url:
        raise ValueError("HACKER_NEWS_API_URL is not configured")
    try:
        request = urllib.request.Request(
            api_url,
            headers={"User-Agent": "Monarch-AI-Bot/1.0"}
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            data = response.read().decode("utf-8")
            print("Hacker News API connection successful")
            print("Status Code:", response.status)
            print("Raw API Response:")
            print(data)
            return data
    except urllib.error.HTTPError as e:
        print(f"Hacker News API HTTP error: {e.code} - {e.reason}")
        return None
    except urllib.error.URLError as e:
        print(f"Hacker News API connection failed: {e.reason}")
        return None
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return None

def fetch_hacker_news_comments(story_id: int, limit: int = 5, offset: int = 0):
    """
    Fetch comments for a Hacker News story.
    Supports pagination through offset and limit.
    """
    if not isinstance(limit, int) or not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    if not isinstance(offset, int) or offset < 0:
        raise ValueError("offset must be a non-negative integer")
    base_url = "https://hacker-news.firebaseio.com/v0"
    headers = {"User-Agent": "Monarch-AI-Bot/1.0"}
    try:
        story_request = urllib.request.Request(f"{base_url}/item/{story_id}.json", headers=headers)
        with urllib.request.urlopen(story_request, timeout=15) as response:
            story_data = json.loads(response.read().decode("utf-8"))
        if not story_data or story_data.get("type") != "story":
            return []
        comment_ids = story_data.get("kids", [])
        selected_ids = comment_ids[offset:offset + limit]
        comments = []
        for comment_id in selected_ids:
            try:
                comment_request = urllib.request.Request(f"{base_url}/item/{comment_id}.json", headers=headers)
                with urllib.request.urlopen(comment_request, timeout=10) as response:
                    comment_data = json.loads(response.read().decode("utf-8"))
                comment_text = comment_data.get("text")
                if not comment_text or comment_data.get("deleted") or comment_data.get("dead"):
                    continue
                comment_timestamp = comment_data.get("time")
                comment_datetime = datetime.datetime.fromtimestamp(comment_timestamp, datetime.timezone.utc) if comment_timestamp else None
                comments.append({
                    "comment_id": comment_data.get("id"),
                    "author": comment_data.get("by"),
                    "text": comment_text,
                    "date": comment_datetime.strftime("%Y-%m-%d") if comment_datetime else None,
                    "time": comment_datetime.strftime("%H:%M:%S UTC") if comment_datetime else None
                })
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
                continue
        return comments
    except urllib.error.HTTPError as e:
        print(f"Hacker News story HTTP error: {e.code} - {e.reason}")
        return []
    except urllib.error.URLError as e:
        print(f"Hacker News connection failed: {e.reason}")
        return []
    except Exception as e:
        print(f"Comment retrieval failed: {str(e)}")
        return []

def get_more_hacker_news_comments(story_id: int, offset: int = 5, limit: int = 5):
    """
    Retrieve the next batch of comments for a Hacker News story.
    """
    comments = fetch_hacker_news_comments(story_id, limit=limit, offset=offset)
    print(f"Retrieved {len(comments)} additional comments for story {story_id}")
    return comments

def search_hacker_news(query: str = None, start_date: str = None, end_date: str = None, hits_per_page: int = 20):
    """
    Search Hacker News stories by keyword and optional date range.
    If no keyword is provided, retrieves the latest stories.
    Automatically retrieves the first 5 comments for each story.
    """
    api_url = os.getenv("HACKER_NEWS_SEARCH_API_URL")
    if not api_url:
        raise ValueError("HACKER_NEWS_SEARCH_API_URL is not configured")
    if query is not None and not isinstance(query, str):
        raise ValueError("query must be a string or None")
    if not isinstance(hits_per_page, int) or not 1 <= hits_per_page <= 100:
        raise ValueError("hits_per_page must be between 1 and 100")
    try:
        query = query.strip() if query else None
        numeric_filters = []
        if start_date:
            start_timestamp = int(datetime.datetime.strptime(start_date, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc).timestamp())
            numeric_filters.append(f"created_at_i>={start_timestamp}")
        if end_date:
            end_datetime = datetime.datetime.strptime(end_date, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc) + datetime.timedelta(days=1)
            end_timestamp = int(end_datetime.timestamp())
            numeric_filters.append(f"created_at_i<{end_timestamp}")
        if start_date and end_date and start_date > end_date:
            raise ValueError("start_date cannot be later than end_date")
        params = {
            "tags": "story",
            "hitsPerPage": hits_per_page
        }
        if query:
            params["query"] = query
        if numeric_filters:
            params["numericFilters"] = ",".join(numeric_filters)
        search_url = f"https://hn.algolia.com/api/v1/search_by_date?{urllib.parse.urlencode(params)}"
        request = urllib.request.Request(search_url, headers={"User-Agent": "Monarch-AI-Bot/1.0"})
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
        results = []
        for story in data.get("hits", []):
            story_id = story.get("story_id") or story.get("objectID")
            comments = fetch_hacker_news_comments(int(story_id), limit=5) if story_id else []
            results.append({
                "story_id": int(story_id) if story_id else None,
                "headline": story.get("title"),
                "link": story.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
                "date": story.get("created_at", "")[:10],
                "time": story.get("created_at", "")[11:19] + " UTC",
                "author": story.get("author"),
                "points": story.get("points", 0),
                "comments": comments
            })
        search_type = f"query={query}" if query else "latest news"
        print(f"Hacker News search successful | {search_type} | results={len(results)}")
        return results
    except ValueError:
        raise
    except urllib.error.HTTPError as e:
        print(f"Hacker News API HTTP error: {e.code} - {e.reason}")
        return None
    except urllib.error.URLError as e:
        print(f"Hacker News API connection failed: {e.reason}")
        return None
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        return None

def clean_output(data):
    import re
    from html import unescape
    if isinstance(data, dict):
        return {key: clean_output(value) for key, value in data.items()}
    if isinstance(data, list):
        return [clean_output(item) for item in data]
    if isinstance(data, str):
        text = unescape(data)
        text = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", r"\2 (\1)", text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"</(p|div|blockquote|li|h[1-6])\s*>", "\n", text, flags=re.IGNORECASE)
        text = re.sub(r"<li\b[^>]*>", "- ", text, flags=re.IGNORECASE)
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r" *\n *", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
    return data

def test_hacker_news_search():
    import json
    import time
    test_start = time.perf_counter()
    request_delay = 1
    test_cases = [
        {
            "name": "1. Latest Hacker News",
            "args": {"hits_per_page": 2}
        },
        {
            "name": "2. Keyword Search - Google",
            "args": {"query": "google", "hits_per_page": 2}
        },
        {
            "name": "3. Keyword Search - NVIDIA",
            "args": {"query": "nvidia", "hits_per_page": 2}
        },
        {
            "name": "4. Date Range Search - AI News",
            "args": {"query": "AI", "start_date": "2026-12-01", "end_date": "2026-12-24", "hits_per_page": 2}
        },
        {
            "name": "5. Date Range Search - All Stories",
            "args": {"start_date": "2026-12-01", "end_date": "2026-12-24", "hits_per_page": 2}
        },
        {
            "name": "6. Specific Date Search",
            "args": {"query": "OpenAI", "start_date": "2026-12-20", "end_date": "2026-12-20", "hits_per_page": 2}
        }
    ]
    for index, test_case in enumerate(test_cases):
        print("\n" + "=" * 70)
        print(test_case["name"])
        print("=" * 70)
        case_start = time.perf_counter()
        try:
            result = search_hacker_news(**test_case["args"])
            if result is not None:
                cleaned_result = clean_output(result)
                print(f"Status: PASSED | Stories retrieved: {len(cleaned_result)}")
                print(json.dumps(cleaned_result, indent=4))
            else:
                print("Status: FAILED | No result returned")
        except Exception as e:
            print(f"Status: ERROR | {str(e)}")
        finally:
            elapsed = time.perf_counter() - case_start
            print(f"Execution time: {elapsed:.2f} seconds")
        if index < len(test_cases) - 1:
            time.sleep(request_delay)
    # COMMENT RETRIEVAL TESTS
    story_id = 50611576
    comment_tests = [
        {
            "name": "7. Fetch First 5 Comments",
            "args": {"limit": 5, "offset": 0},
            "function": fetch_hacker_news_comments
        },
        {
            "name": "8. Fetch Next 5 Comments",
            "args": {"limit": 5, "offset": 5},
            "function": get_more_hacker_news_comments
        },
        {
            "name": "9. Fetch Comments with Custom Limit - 2",
            "args": {"limit": 2, "offset": 0},
            "function": fetch_hacker_news_comments
        },
        {
            "name": "10. Fetch Comments with Offset - 10 to 14",
            "args": {"limit": 5, "offset": 10},
            "function": fetch_hacker_news_comments
        }
    ]
    for index, test_case in enumerate(comment_tests):
        print("\n" + "=" * 70)
        print(test_case["name"])
        print("=" * 70)
        case_start = time.perf_counter()
        try:
            comments = test_case["function"](story_id, **test_case["args"])
            if comments is not None:
                comments = clean_output(comments)
            print(f"Status: {'PASSED' if comments is not None else 'FAILED'} | Comments retrieved: {len(comments) if comments is not None else 0}")
            print(json.dumps(comments, indent=4))
        except Exception as e:
            print(f"Status: ERROR | {str(e)}")
        finally:
            elapsed = time.perf_counter() - case_start
            print(f"Execution time: {elapsed:.2f} seconds")
        if index < len(comment_tests) - 1:
            time.sleep(request_delay)
    total_elapsed = time.perf_counter() - test_start
    print("\n" + "=" * 70)
    print("TEST SUITE SUMMARY")
    print("=" * 70)
    print(f"Total execution time: {total_elapsed:.2f} seconds")
    print(f"Request delay: {request_delay} second(s)")
    print("All timing and delay measurements are limited to this test function.")
if __name__ == "__main__":
    test_hacker_news_search()