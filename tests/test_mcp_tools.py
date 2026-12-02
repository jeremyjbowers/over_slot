# Keyword calls from FastMCP must not collide with the positional user.
import json
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase

from overslot.mcp_app import reads
from overslot.mcp_app.context import reset_current_user, set_current_user
from overslot.mcp_app.db import db_sync as real_db_sync
from overslot.mcp_app.tools import build_mcp
from overslot.models import (
    Article,
    Player,
    PlayerRanking,
    PlayerStatSeason,
    Ranking,
    Subscription,
)


class MCPToolKeywordDispatchTestCase(TestCase):
    """
    FastMCP calls a tool with the client's keywords. The local runner then
    calls the read function as func(user, **keywords). When a tool shadowed
    its read function, that second call was the tool itself:
    search_players(user, query="Condon") raised
    "got multiple values for argument 'query'".
    """

    def setUp(self):
        self.user = User.objects.create_user(
            username="mcp-tools", email="mcp-tools@example.com", password="x"
        )
        Subscription.objects.create(user=self.user, status="active")
        self.player = Player.objects.create(
            name="Trevor Condon",
            slug="trevor-condon",
            position="SS",
            school="Vanderbilt",
        )
        self.article = Article.objects.create(
            headline="Trevor Condon scouting",
            slug="condon-report",
            article_type="scouting",
            body="Condon report body",
            publish=True,
            active=True,
        )
        self.ranking = Ranking.objects.create(
            year="2027",
            draft_level="College",
            headline="Condon board",
            slug="condon-board",
            publish=True,
            active=True,
            is_mock_draft=False,
        )
        PlayerRanking.objects.create(
            player=self.player,
            ranking=self.ranking,
            rank=1,
            position="SS",
            school="Vanderbilt",
        )
        self.mock = Ranking.objects.create(
            year="2027",
            draft_level="Overall",
            headline="Condon mock",
            slug="condon-mock",
            publish=True,
            active=True,
            is_mock_draft=True,
        )
        PlayerRanking.objects.create(
            player=self.player,
            ranking=self.mock,
            rank=1,
            mock_pick_number=4,
            mock_team="Baltimore Orioles",
        )
        PlayerStatSeason.objects.create(
            player=self.player,
            year="2026",
            level="College",
            school="Vanderbilt",
        )

        self.dispatched = []

        async def recording_db_sync(func, /, *args, **kwargs):
            # Same shape as _run_local: positional user, client fields by name.
            self.dispatched.append((func, args, kwargs))
            return await real_db_sync(func, *args, **kwargs)

        patcher = patch("overslot.mcp_app.tools.db_sync", recording_db_sync)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.tools = {
            tool.name: tool for tool in build_mcp(mode="local")._tool_manager.list_tools()
        }

    async def _call(self, name, **client_kwargs):
        tool = self.tools[name]
        token = set_current_user(self.user)
        try:
            # FastMCP validates the client object, then calls fn(**keywords).
            raw = await tool.fn_metadata.call_fn_with_arg_validation(
                tool.fn,
                tool.is_async,
                client_kwargs,
                None,
            )
        finally:
            reset_current_user(token)
        data = json.loads(raw)
        self.assertNotIn("error", data, data)

        func, args, kwargs = self.dispatched[-1]
        self.assertIs(func, getattr(reads, name))
        self.assertEqual(args, (self.user,))
        self.assertEqual(kwargs, client_kwargs)
        return data

    async def test_client_keywords_do_not_collide_with_the_positional_user(self):
        cases = [
            (
                "list_articles",
                {"query": "Condon"},
                lambda data: self.assertEqual(data["articles"][0]["slug"], "condon-report"),
            ),
            (
                "get_article",
                {"slug": "condon-report"},
                lambda data: self.assertEqual(data["headline"], "Trevor Condon scouting"),
            ),
            (
                "list_rankings",
                {"query": "Condon"},
                lambda data: self.assertEqual(data["rankings"][0]["slug"], "condon-board"),
            ),
            (
                "get_ranking",
                {"slug": "condon-board"},
                lambda data: self.assertEqual(data["players_total"], 1),
            ),
            (
                "list_mock_drafts",
                {"query": "Condon"},
                lambda data: self.assertEqual(data["mock_drafts"][0]["slug"], "condon-mock"),
            ),
            (
                "get_mock_draft",
                {"slug": "condon-mock"},
                lambda data: self.assertEqual(data["players"][0]["mock_pick_number"], 4),
            ),
            (
                "search_players",
                {"query": "Condon"},
                lambda data: self.assertEqual(data["players"][0]["slug"], "trevor-condon"),
            ),
            (
                "get_player",
                {"slug": "trevor-condon"},
                lambda data: self.assertEqual(data["name"], "Trevor Condon"),
            ),
            (
                "list_player_stat_seasons",
                {"player": "trevor-condon"},
                lambda data: self.assertEqual(
                    data["trackman_stat_seasons"][0]["year"], "2026"
                ),
            ),
        ]
        self.assertEqual(set(self.tools), {name for name, _kwargs, _check in cases})

        for name, client_kwargs, check in cases:
            with self.subTest(tool=name):
                data = await self._call(name, **client_kwargs)
                check(data)
