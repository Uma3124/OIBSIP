import webbrowser
import urllib.parse


class WebSearchSkill:
    """Performs web searches by launching queries in the user's default browser."""

    @staticmethod
    def search(query: str, auto_open: bool = True) -> str:
        """
        Takes a search query, constructs the search URL, and opens it in the default browser.
        Returns the spoken response confirmation.
        """
        if not query or not query.strip():
            return "What would you like me to search for?"

        cleaned_query = query.strip()
        encoded = urllib.parse.quote_plus(cleaned_query)

        # Check if YouTube search is requested
        if "youtube" in cleaned_query.lower():
            yt_term = cleaned_query.lower().replace("youtube", "").replace("on", "").replace("in", "").strip()
            yt_encoded = urllib.parse.quote_plus(yt_term if yt_term else cleaned_query)
            url = f"https://www.youtube.com/results?search_query={yt_encoded}"
            service_name = "YouTube"
        else:
            url = f"https://www.google.com/search?q={encoded}"
            service_name = "Google"

        if auto_open:
            try:
                webbrowser.open_new_tab(url)
            except Exception as e:
                return f"I found search results for {cleaned_query}, but couldn't open the browser: {e}"

        return f"Searching {service_name} for '{cleaned_query}'. Opening results in your browser now."
