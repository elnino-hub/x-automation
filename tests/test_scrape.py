"""Offline tests for how the scraper recognises X's JS. Run: pytest tests/

The snippets are trimmed from X's web client as of its late-2026 deploy, where
chunks have opaque hashed names and the mutation is called CreateTweet.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "execution"))

import main  # noqa: E402

PAGE = (
    '<script src="https://abs.twimg.com/x-web/x-web/entry-client-logged-out-C-BORvkz.js"></script>'
)

CREATE_TWEET_CHUNK = (
    "...,params:{id:`zwIl3gzlDzG3cQHr9V4fZg`,metadata:{},name:`CreateTweet`,"
    "operationKind:`mutation`,text:null,providedVariables:{"
    "__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider:Fe,"
    "__relay_internal__pv__replydownvoteenabledrelayprovider:ne}}"
)

# A different mutation with the same shape must not be picked
NOTE_TWEET_CHUNK = (
    "params:{id:`Bon3Eb993oBh37byIClZbw`,metadata:{},name:`createTweetNoteTweetMutation`,"
    "operationKind:`mutation`,text:null}"
)

SIGNING_CHUNK = "[ee,te]=[P.a(e[35],16),P.b(P.c(e[12],16),P.d(e[46],16)),P.e(e[40],16)]"


def test_entry_script_without_assets_segment():
    assert main._entry_scripts(PAGE) == ["entry-client-logged-out-C-BORvkz.js"]


def test_entry_script_with_assets_segment_still_found():
    html = '<script src="https://abs.twimg.com/x-web/x-web/assets/main-AbCd1234.js">'
    assert main._entry_scripts(html) == ["assets/main-AbCd1234.js"]


def test_chunk_refs_follow_opaque_names():
    text = 'import(`./assets/CQCF0E46.js`),__vite__mapDeps(["assets/aF1PfmCv.js","./assets/Dvyira9N.js"])'
    assert main._chunk_refs(text) == ["CQCF0E46.js", "aF1PfmCv.js", "Dvyira9N.js"]


def test_finds_create_tweet_id_op_and_variables():
    qid, op, names = main._find_create_tweet(CREATE_TWEET_CHUNK)
    assert (qid, op) == ("zwIl3gzlDzG3cQHr9V4fZg", "CreateTweet")
    assert names == [
        "__relay_internal__pv__xclientsfeaturesappviewerisloggedinrelayprovider",
        "__relay_internal__pv__replydownvoteenabledrelayprovider",
    ]


def test_old_operation_name_still_matches():
    old = CREATE_TWEET_CHUNK.replace("CreateTweet", "createTweetMutation")
    assert main._find_create_tweet(old)[1] == "createTweetMutation"


def test_ignores_note_tweet_mutation():
    assert main._find_create_tweet(NOTE_TWEET_CHUNK) is None


def test_signing_script_recognised_by_content():
    assert main._is_signing_script(SIGNING_CHUNK)
    assert not main._is_signing_script("(e[5],16) only once")
    assert not main._is_signing_script(CREATE_TWEET_CHUNK)
