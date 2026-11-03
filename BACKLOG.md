# Backlog – future enhancements (for Project Activity 4)

| Priority | Item | Why it helps |
|----------|------|--------------|
| High | Show the route on a map (Leaflet map or MapQuest Static Map API, through the Flask server so the key stays hidden) | Visual directions |
| High | Automated tests with `pytest` + GitHub Actions to run them on every PR | Catches bugs before merge |
| High | Multiple stops (waypoints) – the API accepts more than one `to` | Real trips have stops |
| Medium | Compare fastest vs shortest route side by side | Helps the user choose |
| Medium | Location suggestions while typing (MapQuest Search Ahead API) | Fewer 402 errors from typos |
| Medium | Traffic incidents on the route (MapQuest Traffic API) | Better arrival estimates |
| Medium | Directions in another language (`locale` option) | Wider audience |
| Low | Dark mode and a print-friendly version of the directions | Comfort and offline use |
| Low | Deploy online (e.g. a free Python host) instead of localhost | Others can use it |
| Low | Cache repeated searches | Saves free API quota |
