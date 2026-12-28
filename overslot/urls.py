from django.contrib import admin
from django.urls import include, path, re_path
from django.contrib.auth.views import LogoutView
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap

from overslot import views, subscription_views, duplicate_views, account_views, team_duplicate_views, cache_admin_views, stat_link_views, photo_upload_views
from overslot.mcp_app import views as mcp_views
from overslot.admin import admin_site
from overslot.feeds import ArticlesFeed, RankingsFeed, MockDraftsFeed
from . import auth
from .sitemaps import StaticViewSitemap, ArticleSitemap, StockWatchArticleSitemap, RankingSitemap, PlayerSitemap, MockDraftSitemap, GamesSitemap

urlpatterns = [
    # Internal data status (admin only)
    path('admin/data-status/', duplicate_views.data_status, name='data_status'),
    path('admin/bust-homepage-cache/', views.bust_homepage_cache, name='bust_homepage_cache'),
    # Cache Management URLs (admin only)
    path('admin/cache/', cache_admin_views.cache_dashboard, name='cache_dashboard'),
    path('admin/cache/delete/', cache_admin_views.cache_delete_key, name='cache_delete_key'),
    path('admin/cache/bust-homepage/', cache_admin_views.cache_bust_homepage, name='cache_bust_homepage'),
    path('admin/cache/bust-articles/', cache_admin_views.cache_bust_articles, name='cache_bust_articles'),
    path('admin/cache/bust-rankings/', cache_admin_views.cache_bust_rankings, name='cache_bust_rankings'),
    path('admin/cache/bust-all/', cache_admin_views.cache_bust_all, name='cache_bust_all'),
    path('admin/cache/clear-all/', cache_admin_views.cache_clear_all, name='cache_clear_all'),
    # Duplicate Management URLs (admin only)
    path('admin/duplicates/', duplicate_views.duplicate_dashboard, name='duplicate_dashboard'),
    path('admin/duplicates/review/', duplicate_views.review_duplicate, name='review_duplicate'),
    path('admin/duplicates/review/<uuid:player1_uuid>/<uuid:player2_uuid>/', duplicate_views.review_duplicate_pair, name='review_duplicate_pair'),
    path('admin/duplicates/merge/<uuid:player1_uuid>/<uuid:player2_uuid>/', duplicate_views.merge_players, name='merge_players'),
    path('admin/duplicates/separate/<uuid:player1_uuid>/<uuid:player2_uuid>/', duplicate_views.mark_separate, name='mark_separate'),
    path('admin/duplicates/history/', duplicate_views.duplicate_history, name='duplicate_history'),
    path('admin/duplicates/search/', duplicate_views.search_duplicates, name='search_duplicates'),
    path('admin/duplicates/check/<uuid:player1_uuid>/<uuid:player2_uuid>/', duplicate_views.manual_duplicate_check, name='manual_duplicate_check'),
    path('admin/duplicates/suggest/', duplicate_views.suggest_duplicate, name='suggest_duplicate'),
    
    # College stat lines whose school doesn't match the player (admin only)
    path('admin/stat-links/', stat_link_views.stat_link_queue, name='stat_link_queue'),
    path('admin/stat-links/player/<uuid:player_uuid>/', stat_link_views.stat_link_player, name='stat_link_player'),
    path('admin/stat-links/player/<uuid:player_uuid>/decide/', stat_link_views.stat_link_decide, name='stat_link_decide'),

    # Player photo uploads (admin only)
    path('admin/player-photos/', photo_upload_views.player_photo_upload, name='player_photo_upload'),

    # Team Duplicate Management URLs (admin only)
    path('admin/team-duplicates/', team_duplicate_views.team_duplicate_dashboard, name='team_duplicate_dashboard'),
    path('admin/team-duplicates/review/', team_duplicate_views.review_team_duplicate, name='review_team_duplicate'),
    path('admin/team-duplicates/review/<int:team1_id>/<int:team2_id>/', team_duplicate_views.review_team_duplicate_pair, name='review_team_duplicate_pair'),
    path('admin/team-duplicates/merge/<int:team1_id>/<int:team2_id>/', team_duplicate_views.merge_teams, name='merge_teams'),
    path('admin/team-duplicates/separate/<int:team1_id>/<int:team2_id>/', team_duplicate_views.mark_teams_separate, name='mark_teams_separate'),
    path('admin/team-duplicates/history/', team_duplicate_views.team_duplicate_history, name='team_duplicate_history'),

    path("admin/", admin_site.urls),
    # Summernote editor URLs (includes image upload endpoints)
    path('summernote/', include('django_summernote.urls')),

    path("articles/", views.articles_list, name="articles_list"),
    path("articles/rss.xml", ArticlesFeed(), name="articles_rss"),
    path("articles/collections/<slug:slug>/", views.collection_articles_list, name="collection_articles_list"),
    path("articles/<slug:slug>/", views.articles_detail, name="articles_detail"),

    path("stock-watch/", views.stock_watch_list, name="stock_watch_list"),
    path("stock-watch/<slug:slug>/", views.stock_watch_detail, name="stock_watch_detail"),

    path("rankings/", views.rankings_list, name="rankings_list"),
    path("rankings/rss.xml", RankingsFeed(), name="rankings_rss"),
    path("rankings/<slug:slug>/", views.rankings_detail, name="rankings_detail"),

    path("mock-drafts/", views.mock_drafts_list, name="mock_drafts_list"),
    path("mock-drafts/rss.xml", MockDraftsFeed(), name="mock_drafts_rss"),
    path("mock-drafts/<slug:slug>/", views.mock_drafts_detail, name="mock_drafts_detail"),

    # Share links: legacy /s/<base64url>/ or DB-backed /my-mock-draft/<uuid>/ (short, chat-friendly).
    path("my-mock-draft/s/<str:draft_share>/", views.my_mock_draft_share, name="my_mock_draft_shared"),
    path("my-mock-draft/<uuid:share_id>/", views.my_mock_draft_share_by_uuid, name="my_mock_draft_shared_uuid"),
    path("my-mock-draft/", views.my_mock_draft, name="my_mock_draft"),
    path("api/my-mock-draft/share/", views.mock_draft_share_create, name="mock_draft_share_create"),

    path("players/<slug:slug>/", views.players_detail, name="players_detail"),

    # Hitters lists
    path("hitters/college/", views.college_hitters_list, name="college_hitters_list"),
    path("hitters/college/<int:year>/", views.college_hitters_year, name="college_hitters_year"),
    path("hitters/high-school/", views.hs_hitters_list, name="hs_hitters_list"),
    path("hitters/high-school/<int:year>/", views.hs_hitters_year, name="hs_hitters_year"),

    # Stats lists (643 stats)
    path("stats/", views.stats_list, name="stats_list"),
    path("stats/hit/<int:year>/", views.stats_hit_year, name="stats_hit_year"),
    path("stats/pitch/<int:year>/", views.stats_pitch_year, name="stats_pitch_year"),

    path("videos/", views.videos_list, name="videos_list"),
    path("reels/", views.reels_list, name="reels_list"),

    path("live-games/", views.games_list, name="games_list"),
    path("live-games/<int:year>/<int:month>/<int:day>/", views.games_list, name="games_list_date"),

    path("teams/", views.teams_list, name="teams_list"),
    path("teams/<slug:slug>/", views.team_detail, name="team_detail"),

    path("draft-archive/", views.draft_archive, name="draft_archive"),
    path("about-us/", views.about_us, name="about_us"),

    path("", views.index, name="index"),

    # SEO
    path("robots.txt", views.robots_txt, name="robots_txt"),
    path(
        "sitemap.xml",
        sitemap,
        {"sitemaps": {
            # High priority - important for SEO
            "mock_drafts": MockDraftSitemap(),
            "games": GamesSitemap(),
            # Standard priority
            "static": StaticViewSitemap(),
            "articles": ArticleSitemap(),
            "stock_watch": StockWatchArticleSitemap(),
            "rankings": RankingSitemap(),
            "players": PlayerSitemap(),
        }},
        name="django.contrib.sitemaps.views.sitemap",
    ),

    path("api/search/", views.search, name="search"),
    path("api/v1/players/", views.api_players, name="api_players"),

    # Read API used by the MCP server. Bearer overslot_… keys, published content only.
    path("api/mcp/v1/articles/", mcp_views.articles_list, name="mcp_articles_list"),
    path("api/mcp/v1/articles/<slug:slug>/", mcp_views.articles_detail, name="mcp_articles_detail"),
    path("api/mcp/v1/rankings/", mcp_views.rankings_list, name="mcp_rankings_list"),
    path("api/mcp/v1/rankings/<slug:slug>/", mcp_views.rankings_detail, name="mcp_rankings_detail"),
    path("api/mcp/v1/mock-drafts/", mcp_views.mock_drafts_list, name="mcp_mock_drafts_list"),
    path("api/mcp/v1/mock-drafts/<slug:slug>/", mcp_views.mock_drafts_detail, name="mcp_mock_drafts_detail"),
    path("api/mcp/v1/players/", mcp_views.players_search, name="mcp_players_search"),
    path("api/mcp/v1/players/<slug:slug>/", mcp_views.players_detail, name="mcp_players_detail"),
    path("api/mcp/v1/player-stat-seasons/", mcp_views.player_stat_seasons, name="mcp_player_stat_seasons"),

    # Subscription URLs
    path('subscription/', subscription_views.subscription_dashboard, name='subscription_dashboard'),
    path('subscription/checkout/', subscription_views.create_checkout_session, name='create_checkout_session'),
    path('subscription/success/', subscription_views.subscription_success, name='subscription_success'),
    path('subscription/cancel/', subscription_views.cancel_subscription, name='cancel_subscription'),
    path('subscription/billing/', subscription_views.manage_billing, name='manage_billing'),
    path('subscription/resync/', subscription_views.stripe_subscription_resync, name='stripe_subscription_resync'),
    path('webhooks/stripe/', subscription_views.stripe_webhook, name='stripe_webhook'),

    # Authentication URLs
    # Use magic link authentication only
    path('accounts/login/', auth.magic_link_view, name='account_login'),
    path('accounts/signup/', auth.magic_link_signup_view, name='account_signup'),
    path('accounts/', include('allauth.urls')),  # This includes all django-allauth URLs
    path('magic-link/', auth.magic_link_view, name='magic_link'),
    path('magic-link/signup/', auth.magic_link_signup_view, name='magic_link_signup'),
    # Compatibility: allow reverse with 'slug' kwarg used by older tests
    path('magic-link/verify/<slug:slug>/', auth.magic_link_verify_view_slug, name='magic_link_verify'),
    path('magic-link/verify/<path:token>/', auth.magic_link_verify_view, name='magic_link_verify'),


    # Account Management URLs
    path('account/', account_views.account_dashboard, name='account_dashboard'),
    path('account/api-keys/', account_views.account_api_keys, name='account_api_keys'),
    path('account/email/add/', account_views.add_secondary_email, name='add_secondary_email'),
    path('account/email/<int:email_id>/remove/', account_views.remove_secondary_email, name='remove_secondary_email'),
    path('account/email/<int:email_id>/resend/', account_views.resend_verification_email, name='resend_verification_email'),
    # allow empty token via regex path
    re_path(r'^account/email/verify/(?P<token>.*)$', account_views.verify_secondary_email, name='verify_secondary_email'),

]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)