"""Client helper for the JSONPlaceholder fake REST API (sample data for learning)."""

import requests

POSTS_URL = "https://jsonplaceholder.typicode.com/posts"


def get_posts(user_id=None):
    """Retrieve sample posts from JSONPlaceholder.

    Args:
        user_id: Optional sample user ID. When given it is sent as the
            ``userId`` query parameter so only that user's posts come back.

    Returns:
        A list of dictionaries with the keys ``id``, ``title``, ``body`` and
        ``user_id``. If the API cannot be reached, returns an error status, or
        sends data in an unexpected shape, an empty list is returned so the
        calling view never crashes.
    """
    params = {}
    if user_id is not None:
        params["userId"] = user_id

    try:
        response = requests.get(POSTS_URL, params=params, timeout=10)
        response.raise_for_status()  # raises for 4xx / 5xx responses
        data = response.json()

        posts = []
        for item in data:
            posts.append({
                "id": item["id"],
                "title": item["title"],
                "body": item["body"],
                "user_id": item["userId"],
            })
        return posts
    except (requests.RequestException, ValueError, KeyError, TypeError):
        # RequestException: network/timeout/HTTP errors; ValueError: bad JSON;
        # KeyError/TypeError: JSON that is not the list of posts we expected.
        return []
