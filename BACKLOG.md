# Backlog – future enhancements (for Project Activity 4)

| Priority | Item | Why it helps |
|----------|------|--------------|
| High | Unit tests with `pytest` + GitHub Actions to run them on every PR | Catches bugs before merge |
| High | Multiple stops (waypoints) – the API accepts more than one `to` | Real trips have stops |
| High | Compare fastest vs shortest route side by side | Helps the user choose |
| Medium | Static map image of the route (MapQuest Static Map API) | Visual output |
| Medium | Location suggestions while typing (MapQuest Search Ahead API) | Fewer 402 errors from typos |
| Medium | Traffic incidents on the route (MapQuest Traffic API) | Better arrival estimates |
| Medium | Directions in another language (`locale` option) | Wider audience |
| Low | Export directions to PDF or a text file | Offline use |
| Low | Simple GUI (Tkinter) or web page (Flask) | Easier for non-technical users |
| Low | Cache repeated searches | Saves free API quota |
