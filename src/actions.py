"""Headless, argument-driven runner for the classic AvenirStudio tools.

Invoked by the Studio GUI (via AvenirStudio's own venv) so the tools can be
triggered without the interactive terminal menu. Reuses the existing engine
classes — no logic is duplicated. Mirrors the pattern in src/cron.py.

Usage (run from the repo root, in MPV2's environment):
    python src/actions.py youtube  <account_id> <ollama_model>
    python src/actions.py twitter  <account_id> <ollama_model>
    python src/actions.py afm      <affiliate_link> <twitter_account_id> <ollama_model>
    python src/actions.py outreach
"""
import sys

from status import *
from cache import get_accounts
from classes.Tts import TTS
from classes.Twitter import Twitter
from classes.YouTube import YouTube
from classes.AFM import AffiliateMarketing
from classes.Outreach import Outreach
from llm_provider import select_model
from post_bridge_integration import maybe_crosspost_youtube_short


def _find(provider, account_id):
    for acc in get_accounts(provider):
        if acc["id"] == account_id:
            return acc
    return None


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else ""

    if action == "youtube":
        account_id, model = sys.argv[2], sys.argv[3]
        select_model(model)
        acc = _find("youtube", account_id)
        if not acc:
            error("YouTube account not found."); sys.exit(1)
        yt = YouTube(acc["id"], acc["nickname"], acc["firefox_profile"], acc["niche"], acc["language"])
        yt.generate_video(TTS())
        if yt.upload_video():
            success("Uploaded Short.")
            maybe_crosspost_youtube_short(video_path=yt.video_path,
                                          title=yt.metadata.get("title", ""), interactive=False)
        else:
            warning("YouTube upload failed.")

    elif action == "twitter":
        account_id, model = sys.argv[2], sys.argv[3]
        select_model(model)
        acc = _find("twitter", account_id)
        if not acc:
            error("Twitter account not found."); sys.exit(1)
        Twitter(acc["id"], acc["nickname"], acc["firefox_profile"], acc["topic"]).post()
        success("Done posting.")

    elif action == "afm":
        link, twitter_id, model = sys.argv[2], sys.argv[3], sys.argv[4]
        select_model(model)
        acc = _find("twitter", twitter_id)
        if not acc:
            error("Twitter account for AFM not found."); sys.exit(1)
        afm = AffiliateMarketing(link, acc["firefox_profile"], acc["id"], acc["nickname"], acc["topic"])
        afm.generate_pitch()
        afm.share_pitch("twitter")
        success("Shared affiliate pitch.")

    elif action == "outreach":
        Outreach().start()

    else:
        error("usage: actions.py [youtube|twitter|afm|outreach] ...")
        sys.exit(1)


if __name__ == "__main__":
    main()
