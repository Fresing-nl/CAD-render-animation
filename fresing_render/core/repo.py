"""Where this app lives on GitHub (task 0384: the move from ``smholte`` to the organization). No Blender.

ONE place for the owner and the landing page's address: every link the app, the installer's registry entry and the
tools build comes from here. ``OLD_REPOS`` are earlier addresses: GitHub redirects them (web, git, API, release
downloads), so an app installed before the move still finds new releases; ``PAGES_URL`` is NOT redirected by GitHub
– a custom domain (e.g. render.fresing.nl) would only change that one line."""

OWNER = "Fresing-nl"                                    # the GitHub organization
NAME = "CAD-render-animation"
REPO = f"{OWNER}/{NAME}"
OLD_REPOS = ("smholte/CAD-render-animation",)           # before the move (redirected by GitHub)
REPO_URL = f"https://github.com/{REPO}"
PAGES_URL = f"https://{OWNER.lower()}.github.io/{NAME}/"   # the landing page (task 0047)
DOCS_URL = f"{REPO_URL}/blob/main/docs"


def is_ours(url: str) -> bool:
    """True when ``url`` points at this repository on GitHub, under its new or an old address."""
    low = url.lower()
    return any(f"github.com/{r.lower()}/" in low or low.endswith(f"github.com/{r.lower()}")
               for r in (REPO,) + OLD_REPOS)
