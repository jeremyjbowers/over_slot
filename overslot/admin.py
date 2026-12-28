from django.contrib import admin
from django.contrib.admin import SimpleListFilter
from django_summernote.admin import SummernoteModelAdmin
from django.contrib.admin import AdminSite
from django.urls import reverse_lazy
from django.contrib.auth.models import User, Group
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin, GroupAdmin as DjangoGroupAdmin
from django.db.models import Q, Exists, OuterRef

# Create a custom admin site for content editors
class ContentEditorAdminSite(AdminSite):
    site_title = "Overslot"
    site_header = "Overslot: Content Editor"
    index_title = "Content Management Dashboard"
    
    def get_app_list(self, request, app_label=None):
        """
        Return a sorted list of all the installed apps that have been
        registered in this site.
        """
        app_dict = self._build_app_dict(request, app_label)
        
        # Define the order we want for content editing
        content_priority_order = [
            ('overslot', 'Articles'),
            ('overslot', 'Collections'),
            ('overslot', 'Stock watch articles'),
            ('overslot', 'Rankings'), 
            ('overslot', 'Authors'),
            ('overslot', 'Players'),
            ('overslot', 'Player photo uploads'),
            ('overslot', 'Player rankings'),
            ('overslot', 'Subscriptions'),
            ('overslot', 'Player ranking carrying tools'),
            ('overslot', 'Duplicate decisions'),
            ('auth', 'Users'),
            ('auth', 'Groups'),
            ('sites', 'Sites'),
            ('socialaccount', 'Social accounts'),
            ('socialaccount', 'Social applications'),
            ('socialaccount', 'Social application tokens'),
            ('account', 'Email addresses'),
            ('account', 'Email confirmations'),
        ]
        
        # Convert to list and sort based on our priority
        app_list = list(app_dict.values())
        
        # Sort models within each app based on content editor priorities
        for app in app_list:
            if app['app_label'] == 'overslot':
                # For overslot app, put content models first
                priority_models = ['Articles', 'Stock watch articles', 'Rankings', 'Authors']
                support_models = ['Players', 'Player photo uploads', 'Player rankings'] 
                admin_models = ['Subscriptions', 'Player ranking carrying tools', 'Duplicate decisions']
                
                def model_sort_key(model):
                    name = model['name']
                    if name in priority_models:
                        return (0, priority_models.index(name))
                    elif name in support_models:
                        return (1, support_models.index(name))
                    elif name in admin_models:
                        return (2, admin_models.index(name))
                    else:
                        return (3, name)
                
                app['models'] = sorted(app['models'], key=model_sort_key)
            
            elif app['app_label'] == 'auth':
                # For auth app, Users first, then Groups
                auth_order = ['Users', 'Groups']
                def auth_sort_key(model):
                    name = model['name']
                    return auth_order.index(name) if name in auth_order else 999
                app['models'] = sorted(app['models'], key=auth_sort_key)
        
        # Sort apps based on content editor importance
        def app_sort_key(app):
            label = app['app_label']
            # Content apps first
            if label == 'overslot':
                return 0
            # User management second  
            elif label == 'auth':
                return 1
            # Less important apps last
            else:
                return 2
        
        app_list = sorted(app_list, key=app_sort_key)
        
        return app_list

# Replace the default admin site with our custom one
admin_site = ContentEditorAdminSite(name='admin')

# Override the default admin site's login URL to use magic link authentication
admin_site.site_title = "Over-Slot"
admin_site.site_header = "Over-Slot: Content Editor"
admin_site.index_title = "Content Management Dashboard"

# Custom login method for the admin site
def custom_admin_login(request, extra_context=None):
    """
    Override login to redirect to magic link authentication
    """
    from django.shortcuts import redirect
    from django.contrib.auth import REDIRECT_FIELD_NAME
    from django.urls import reverse
    
    # If user is already authenticated, proceed to admin
    if request.user.is_authenticated:
        return admin_site.login(request, extra_context)
    
    # Get the redirect URL (where to go after login)
    redirect_to = request.GET.get(REDIRECT_FIELD_NAME, request.get_full_path())
    
    # Redirect to magic link login with next parameter
    magic_link_url = reverse('account_login')
    if redirect_to:
        magic_link_url += f'?{REDIRECT_FIELD_NAME}={redirect_to}'
    
    return redirect(magic_link_url)

# Override the admin site's login method
admin_site.login = custom_admin_login

# Also set the global admin.site for backwards compatibility
admin.site = admin_site

# Import models
from overslot.models import (
    Article,
    Author,
    Collection,
    PodcastEpisode,
    Player,
    Ranking,
    PlayerRanking,
    PlayerRankingCarryingTool,
    StockWatchArticle,
    StockWatchPlayer,
    Subscription,
    SubscriptionNotice,
    StripeWebhookEvent,
    DuplicateDecision,
    UserEmail,
    FeatureFlag,
    SubscriptionPlan,
    SubscriptionPrice,
    Team,
    TeamDuplicateDecision,
    PotentialTeamDuplicate,
    Game,
    MockDraftShare,
    ReadAPIKey,
    PlayerPhotoUpload,
)


@admin.register(Author, site=admin_site)
class AuthorAdmin(SummernoteModelAdmin):
    model = Author
    list_display = ["name", "user", "display_email_column", "founder", "active", "twitter", "bluesky"]
    list_filter = ["active", "founder"]
    list_editable = ["founder", "active"]
    search_fields = ["name", "user__username", "user__email", "email", "bio", "twitter", "bluesky"]
    autocomplete_fields = ["user"]
    readonly_fields = ["created", "last_modified", "display_email_readonly"]
    summernote_fields = ()  # Removed bio from rich text editor
    
    def display_email_column(self, obj):
        """Display the computed email (public email or user email)"""
        email = obj.display_email
        if email:
            if obj.email:
                return f"{email} (public)"
            return f"{email} (from user)"
        return "-"
    display_email_column.short_description = "Email"
    
    def display_email_readonly(self, obj):
        """Show computed email in readonly field"""
        email = obj.display_email
        if email:
            source = "public email" if obj.email else "user email"
            return f"{email} (from {source})"
        return "No email available"
    display_email_readonly.short_description = "Display Email"
    
    fieldsets = (
        (
            "Basic Information",
            {
                "fields": (
                    "name",
                    "display_name",
                    "user",
                    "email",
                    "display_email_readonly",
                    "founder",
                )
            },
        ),
        (
            "Profile",
            {
                "fields": (
                    "photo_url",
                    "bio",
                )
            },
        ),
        (
            "Social Media",
            {
                "fields": (
                    "twitter",
                    "bluesky",
                )
            },
        ),
        (
            "Status",
            {
                "description": (
                    "Inactive authors stay in the backend and on stories; "
                    "they are only hidden from the About Us / authors page."
                ),
                "fields": ("active", "created", "last_modified"),
            },
        ),
    )


@admin.register(Article, site=admin_site)
class ArticleAdmin(SummernoteModelAdmin):
    model = Article
    # --- List / overview ----------------------------------------------------
    list_display = [
        "headline",
        "subhead",
        "publish",
        "article_type",
        "is_carousel",
        "is_free",
        "last_modified",
    ]
    list_editable = ["publish", "is_carousel", "is_free", "article_type"]
    list_filter = [
        "publish",
        "is_carousel",
        "is_free",
        "article_type",
        "authors",
    ]
    search_fields = [
        "headline",
        "subhead",
        "blurb",
        "body",
    ]
    date_hierarchy = "created"
    ordering = ("-created",)

    # --- Form configuration -------------------------------------------------
    summernote_fields = ('body',)
    autocomplete_fields = ["players", "teams", "authors"]

    fieldsets = (
        (
            "Core Content",
            {
                "classes": ["wide"],
                "fields": (
                    "headline",
                    "subhead",
                    "blurb",
                    "featured_image",
                    "body",
                )
            },
        ),
        (
            "Associations",
            {
                "classes": ("collapse",),
                "fields": (
                    "authors",
                    "players",
                    "teams",
                ),
            },
        ),
        (
            "Publishing Controls",
            {
                "fields": (
                    "publish",
                    "is_carousel",
                    "is_free",
                )
            },
        ),
        (
            "Advanced",
            {
                "classes": ("collapse",),
                "fields": (
                    "slug",
                    "regenerate_slug",
                ),
            },
        ),
    )


@admin.register(Collection, site=admin_site)
class CollectionAdmin(admin.ModelAdmin):
    model = Collection
    list_display = ['title', 'slug', 'show_on_homepage', 'active', 'last_modified']
    list_editable = ['show_on_homepage', 'active']
    list_filter = ['show_on_homepage', 'active']
    search_fields = ['title', 'deck', 'slug']
    autocomplete_fields = ['articles']
    prepopulated_fields = {'slug': ('title',)}

    fieldsets = (
        (
            'Collection',
            {
                'classes': ['wide'],
                'fields': ('title', 'deck', 'slug'),
            },
        ),
        (
            'Articles',
            {
                'description': 'Search and select articles to include (publishers can add unpublished drafts; only published articles appear on the public list).',
                'fields': ('articles',),
            },
        ),
        (
            'Homepage',
            {
                'fields': ('show_on_homepage',),
            },
        ),
        (
            'Status',
            {
                'fields': ('active',),
            },
        ),
    )


class StockWatchPlayerInline(admin.StackedInline):
    model = StockWatchPlayer
    autocomplete_fields = ["player"]
    extra = 1
    min_num = 0
    fields = ("player", "direction", "body")


@admin.register(StockWatchArticle, site=admin_site)
class StockWatchArticleAdmin(SummernoteModelAdmin):
    model = StockWatchArticle
    list_display = ["headline", "date", "author", "publish", "is_carousel", "last_modified"]
    list_editable = ["publish", "is_carousel"]
    list_filter = ["date", "author", "publish", "is_carousel"]
    search_fields = ["headline", "deck", "body"]
    date_hierarchy = "date"
    ordering = ("-date", "-created")
    autocomplete_fields = ["author"]
    summernote_fields = ("body",)
    inlines = [StockWatchPlayerInline]

    fieldsets = (
        (
            "Core Content",
            {
                "classes": ["wide"],
                "fields": (
                    "headline",
                    "deck",
                    "featured_image",
                    "date",
                    "author",
                    "body",
                )
            },
        ),
        (
            "Publishing",
            {
                "fields": ("publish", "is_carousel"),
            },
        ),
        (
            "Advanced",
            {
                "classes": ("collapse",),
                "fields": (
                    "slug",
                    "regenerate_slug",
                ),
            },
        ),
    )


@admin.register(StockWatchPlayer, site=admin_site)
class StockWatchPlayerAdmin(admin.ModelAdmin):
    model = StockWatchPlayer
    list_display = ["player", "stock_watch_article", "direction", "last_modified"]
    list_filter = ["direction", "stock_watch_article"]
    search_fields = ["player__name", "body", "stock_watch_article__headline"]
    autocomplete_fields = ["player", "stock_watch_article"]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "player",
                    "stock_watch_article",
                    "direction",
                    "body",
                )
            },
        ),
    )


@admin.register(Player, site=admin_site)
class PlayerAdmin(admin.ModelAdmin):
    model = Player
    list_display = ["name", "position", "school"]
    search_fields = ["name"]


@admin.register(PlayerPhotoUpload, site=admin_site)
class PlayerPhotoUploadAdmin(admin.ModelAdmin):
    model = PlayerPhotoUpload
    list_display = ["original_filename", "label", "public_url_display", "uploaded_by", "created"]
    search_fields = ["original_filename", "label"]
    readonly_fields = ["original_filename", "uploaded_by", "created", "last_modified", "public_url_display"]
    fields = ["image", "label", "original_filename", "uploaded_by", "public_url_display", "created", "last_modified"]

    @admin.display(description="Public URL")
    def public_url_display(self, obj):
        return obj.public_url

    def save_model(self, request, obj, form, change):
        if not obj.uploaded_by_id:
            obj.uploaded_by = request.user
        if obj.image and not obj.original_filename:
            obj.original_filename = obj.image.name.rsplit("/", 1)[-1][:255]
        super().save_model(request, obj, form, change)


@admin.register(PlayerRankingCarryingTool, site=admin_site)
class PlayerRakingCarryingToolAdmin(admin.ModelAdmin):
    model = PlayerRankingCarryingTool
    list_display = ["tool", "score", "description"]
    search_fields = ["tool", "score", "description"]


class PlayerRankingCarryingToolInline(admin.TabularInline):
    model = PlayerRankingCarryingTool
    min_num = 0
    extra = 1


class PlayerRankingInline(admin.TabularInline):
    model = PlayerRanking
    autocomplete_fields = ["player", "carrying_tools"]
    inlines = [PlayerRankingCarryingToolInline]
    min_num = 30
    max_num = 1000
    extra = 0
    classes = ['collapse']
    fieldsets = (
        (
            None,
            {
                "fields": (
                    ("rank", "player"),
                    ("position", "school"),
                    ("age_at_draft",),
                    ('role', 'risk', 'carrying_tools'),
                ),
            },
        ),
    )

@admin.register(PlayerRanking, site=admin_site)
class PlayerRankingAdmin(SummernoteModelAdmin):
    summernote_fields = ('scouting_report',)
    model = PlayerRanking
    list_display = ["ranking", "player", "rank", "school", "school_team", "age_at_draft"]
    search_fields = [
        "player__name",
        "player__school",
        "player__position",
        "position",
        "school",
        "school_team__name",
        "commitment",
        "ranking__year",
        "ranking__draft_level",
    ]
    list_filter = ["ranking", "school_team", "level"]
    autocomplete_fields = ["carrying_tools", "school_team"]
    fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    ("rank", "player"),
                    ("position", "school", "school_team", 'commitment', 'age_at_draft'),
                    ('role', 'risk', 'level'),
                    'scouting_report',
                    'raw_carrying_tools',
                    "carrying_tools",
                ),
            },
        ),
        (
            "Mock Draft Information",
            {
                "fields": (
                    ("mock_team", "mock_pick_number"),
                    "mock_team_logo_url",
                ),
            },
        ),
    )

@admin.register(Ranking, site=admin_site)
class RankingAdmin(SummernoteModelAdmin):
    summernote_fields = ('body',)
    model = Ranking
    # --- List / overview ----------------------------------------------------
    list_display = [
        "year",
        "draft_level",
        "ranking_length",
        "is_mock_draft",
        "mock_draft_version",
        "is_final",
        "current",
        "publish",
        "is_free",
        "is_carousel",
    ]
    list_editable = ["current", "publish", "is_free", "is_carousel"]
    list_filter = [
        "publish",
        "is_free",
        "is_carousel",
        "current",
        "year",
        "is_final",
        "is_draft",
        "is_mock_draft",
        "draft_level",
    ]
    search_fields = [
        "headline",
        "custom_title",
        "year",
        "subhead",
        "blurb",
    ]
    date_hierarchy = "created"
    ordering = ("-year", "-created")

    # --- Form configuration -------------------------------------------------
    fieldsets = (
        (
            "Board Details",
            {
                "fields": (
                    ("year", "ranking_type", "ranking_length"),
                    "draft_level",
                    "is_final",
                    "is_draft",
                    ("is_mock_draft", "mock_draft_version"),
                ),
            },
        ),
        (
            "Editorial Content",
            {
                "classes": ("wide",),
                "fields": (
                    ("headline", "custom_title"),
                    "subhead",
                    "blurb",
                    "featured_image",
                    "body",
                ),
            },
        ),
        (
            "Publishing Controls",
            {
                "fields": (
                    "current",
                    "publish",
                    "is_free",
                    "free_number_to_show",
                    "is_carousel",
                )
            },
        ),
        (
            "Advanced",
            {
                "classes": ("collapse",),
                "fields": (
                    "slug",
                    "regenerate_slug",
                ),
            },
        ),
    )


@admin.register(Subscription, site=admin_site)
class SubscriptionAdmin(admin.ModelAdmin):
    model = Subscription
    list_display = ["user", "status", "collection_paused", "cancel_at_period_end", "plan_name", "current_period_end", "is_active"]
    list_filter = ["status", "collection_paused", "cancel_at_period_end", "plan_name", "created"]
    search_fields = ["user__email", "user__username", "stripe_customer_id", "stripe_subscription_id"]
    autocomplete_fields = ["user"]
    readonly_fields = ["created", "last_modified", "stripe_customer_id", "stripe_subscription_id"]
    
    def is_active(self, obj):
        return obj.is_active
    is_active.boolean = True
    is_active.short_description = "Active"
    
    fieldsets = (
        (
            "User Information",
            {
                "fields": ("user",),
            },
        ),
        (
            "Subscription Details",
            {
                "fields": (
                    "status",
                    "plan_name",
                    "cancel_at_period_end",
                    "canceled_at",
                    "collection_paused",
                    ("current_period_start", "current_period_end"),
                ),
            },
        ),
        (
            "Stripe Information",
            {
                "classes": ("collapse",),
                "fields": (
                    "stripe_customer_id",
                    "stripe_subscription_id",
                    "price_id",
                ),
            },
        ),
        (
            "Timestamps",
            {
                "classes": ("collapse",),
                "fields": (
                    "created",
                    "last_modified",
                ),
            },
        ),
    )


@admin.register(SubscriptionPlan, site=admin_site)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "stripe_product_id", "active", "sort_order", "last_modified"]
    list_editable = ["active", "sort_order"]
    search_fields = ["name", "slug", "stripe_product_id"]
    ordering = ("sort_order", "slug")


@admin.register(SubscriptionPrice, site=admin_site)
class SubscriptionPriceAdmin(admin.ModelAdmin):
    list_display = [
        "plan",
        "interval",
        "currency",
        "amount_decimal",
        "is_active",
        "is_default_for_interval",
        "stripe_price_id",
        "last_modified",
    ]
    list_editable = ["is_active", "is_default_for_interval"]
    list_filter = ["plan", "interval", "is_active", "currency"]
    search_fields = ["stripe_price_id", "plan__slug", "plan__name"]
    actions = ["set_as_default"]

    def set_as_default(self, request, queryset):
        updated = 0
        for price in queryset:
            price.is_active = True
            price.is_default_for_interval = True
            price.save()
            updated += 1
        self.message_user(request, f"Set {updated} price(s) as default for their plan/interval.")
    set_as_default.short_description = "Set selected as default for their plan+interval"


@admin.register(SubscriptionNotice, site=admin_site)
class SubscriptionNoticeAdmin(admin.ModelAdmin):
    list_display = ["subscription", "notice_type", "dedupe_key", "created"]
    list_filter = ["notice_type", "created"]
    search_fields = ["dedupe_key", "subscription__user__email", "subscription__stripe_subscription_id"]
    readonly_fields = ["created", "last_modified"]


@admin.register(StripeWebhookEvent, site=admin_site)
class StripeWebhookEventAdmin(admin.ModelAdmin):
    list_display = ["stripe_event_id", "event_type", "status", "created", "last_modified"]
    list_filter = ["status", "event_type"]
    search_fields = ["stripe_event_id", "event_type", "last_error"]
    readonly_fields = ["created", "last_modified", "stripe_event_id", "payload"]


@admin.register(DuplicateDecision, site=admin_site)
class DuplicateDecisionAdmin(admin.ModelAdmin):
    model = DuplicateDecision
    list_display = ["player1", "player2", "decision", "decided_by", "created"]
    list_filter = ["decision", "created"]
    search_fields = ["player1__name", "player2__name", "decided_by__username"]
    autocomplete_fields = ["player1", "player2", "decided_by"]
    readonly_fields = ["created"]
    
    fieldsets = (
        (
            "Decision Details",
            {
                "fields": (
                    ("player1", "player2"),
                    "decision",
                    "decided_by",
                    "notes",
                ),
            },
        ),
        (
            "Timestamps",
            {
                "classes": ("collapse",),
                "fields": ("created",),
            },
        ),
    )

# ---------------------------------------------------------------------------
# Core system models (Users & Groups)
# ---------------------------------------------------------------------------

# Register User and Group so that related admin inlines / autocomplete_fields
# work correctly. We keep the default Django admin behaviour but attach them to
# our custom admin_site so they appear in the index (lower priority).

@admin.register(User, site=admin_site)
class CustomUserAdmin(DjangoUserAdmin):
    pass


@admin.register(Group, site=admin_site)
class CustomGroupAdmin(DjangoGroupAdmin):
    pass


@admin.register(UserEmail, site=admin_site)
class UserEmailAdmin(admin.ModelAdmin):
    list_display = ['user', 'email', 'is_verified', 'created']
    list_filter = ['is_verified', 'created']
    search_fields = ['email', 'user__email', 'user__username', 'user__first_name', 'user__last_name']
    readonly_fields = ['verification_token', 'created', 'last_modified']
    
    fieldsets = (
        (None, {
            'fields': ('user', 'email', 'is_verified')
        }),
        ('Verification', {
            'fields': ('verification_token',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created', 'last_modified'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(PodcastEpisode, site=admin_site)
class PodcastEpisodeAdmin(admin.ModelAdmin):
    model = PodcastEpisode
    list_display = [
        "title",
        "published_at",
        "publish",
        "featured",
        "episode_number",
    ]
    list_editable = ["publish", "featured"]
    list_filter = ["publish", "featured", "published_at"]
    search_fields = ["title", "guid", "external_url", "audio_url"]
    ordering = ("-published_at",)

    fieldsets = (
        (
            "Episode",
            {
                "fields": (
                    "title",
                    "episode_number",
                    "published_at",
                    "image_url",
                    "description_html",
                )
            },
        ),
        (
            "Links",
            {
                "fields": (
                    "external_url",
                    "audio_url",
                    "audio_mime_type",
                    "audio_bytes",
                )
            },
        ),
        (
            "Identifiers",
            {
                "classes": ("collapse",),
                "fields": (
                    "guid",
                    "slug",
                    "regenerate_slug",
                ),
            },
        ),
        (
            "Publishing",
            {
                "fields": (
                    "publish",
                )
            },
        ),
    )


@admin.register(FeatureFlag, site=admin_site)
class FeatureFlagAdmin(admin.ModelAdmin):
    list_display = [
        "key",
        "name",
        "staff_only",
        "rollout_percentage",
        "general_availability",
        "active",
        "last_modified",
    ]
    list_editable = ["staff_only", "rollout_percentage", "general_availability", "active"]
    search_fields = ["key", "name", "description", "users__username", "users__email"]
    list_filter = ["staff_only", "general_availability", "active", "rollout_percentage"]
    autocomplete_fields = ["users"]
    readonly_fields = ["created", "last_modified"]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    ("key", "name"),
                    "description",
                )
            },
        ),
        (
            "Visibility",
            {
                "fields": (
                    "general_availability",
                    "staff_only",
                    ("rollout_percentage",),
                    "users",
                )
            },
        ),
        (
            "System",
            {
                "classes": ("collapse",),
                "fields": ("active", "created", "last_modified"),
            },
        ),
    )

    actions = ["assign_rollout_users_action"]

    def assign_rollout_users_action(self, request, queryset):
        total_assigned = 0
        for flag in queryset:
            total_assigned += flag.assign_rollout_users(replace=True)
        self.message_user(request, f"Assigned rollout cohorts, total users selected across flags: {total_assigned}")
    assign_rollout_users_action.short_description = "Assign rollout users based on percentage (replace current)"


@admin.register(Team, site=admin_site)
class TeamAdmin(admin.ModelAdmin):
    model = Team
    list_display = ["name", "abbreviation", "current_ranking", "active"]
    list_editable = ["current_ranking", "active"]
    search_fields = ["name", "abbreviation"]
    list_filter = ["active"]


@admin.register(TeamDuplicateDecision, site=admin_site)
class TeamDuplicateDecisionAdmin(admin.ModelAdmin):
    model = TeamDuplicateDecision
    list_display = ["team1", "team2", "decision", "decided_by", "created"]
    list_filter = ["decision", "created"]
    search_fields = ["team1__name", "team2__name", "decided_by__username"]
    autocomplete_fields = ["team1", "team2", "decided_by"]
    readonly_fields = ["created"]
    
    fieldsets = (
        (
            "Decision Details",
            {
                "fields": (
                    ("team1", "team2"),
                    "decision",
                    "decided_by",
                    "primary_team",
                    "notes",
                ),
            },
        ),
        (
            "Timestamps",
            {
                "classes": ("collapse",),
                "fields": ("created",),
            },
        ),
    )


@admin.register(PotentialTeamDuplicate, site=admin_site)
class PotentialTeamDuplicateAdmin(admin.ModelAdmin):
    model = PotentialTeamDuplicate
    list_display = ["team1_name", "team2_name", "similarity_score", "created"]
    list_filter = ["created"]
    search_fields = ["team1_name", "team2_name", "team1_abbreviation", "team2_abbreviation"]
    readonly_fields = ["team1", "team2", "similarity_score", "match_reasons", "team1_name", "team2_name", "team1_abbreviation", "team2_abbreviation"]
    ordering = ["-similarity_score"]


class HasRankedTeamFilter(SimpleListFilter):
    title = 'has ranked team'
    parameter_name = 'has_ranked_team'

    def lookups(self, request, model_admin):
        return (
            ('yes', 'Yes - Has ranked team'),
            ('no', 'No - No ranked teams'),
        )

    def queryset(self, request, queryset):
        # Check if home_team or away_team has an NCAA ranking
        # Check both the team's current_ranking field and the game's team ranking fields
        if self.value() == 'yes':
            # Games where home_team OR away_team has a ranking
            return queryset.filter(
                Q(home_team__current_ranking__isnull=False) |
                Q(away_team__current_ranking__isnull=False) |
                Q(home_team_ranking__isnull=False) |
                Q(away_team_ranking__isnull=False)
            ).distinct()
        elif self.value() == 'no':
            # Games where NEITHER team has a ranking
            # A team has no ranking if: team is null OR (current_ranking is null AND game ranking is null)
            return queryset.exclude(
                Q(home_team__current_ranking__isnull=False) |
                Q(away_team__current_ranking__isnull=False) |
                Q(home_team_ranking__isnull=False) |
                Q(away_team_ranking__isnull=False)
            ).distinct()
        return queryset


@admin.register(MockDraftShare, site=admin_site)
class MockDraftShareAdmin(admin.ModelAdmin):
    list_display = ['id', 'created_at', 'payload_size']
    list_filter = ['created_at']
    readonly_fields = ['id', 'created_at', 'payload']
    ordering = ['-created_at']

    @staticmethod
    def payload_size(obj):
        return len(obj.payload) if obj.payload else 0


@admin.register(ReadAPIKey, site=admin_site)
class ReadAPIKeyAdmin(admin.ModelAdmin):
    list_display = ["user", "label", "token_prefix", "active", "last_used_at", "revoked_at", "created"]
    list_filter = ["active"]
    search_fields = ["user__email", "user__username", "label", "token_prefix"]
    readonly_fields = [
        "token_prefix",
        "token_hash",
        "token_secret",
        "last_used_at",
        "revoked_at",
        "created",
        "last_modified",
    ]
    raw_id_fields = ["user"]
    actions = ["revoke_keys"]

    @admin.action(description="Revoke selected read API keys")
    def revoke_keys(self, request, queryset):
        count = 0
        for key in queryset:
            if key.revoked_at is None and key.active:
                key.revoke()
                count += 1
        self.message_user(request, f"Revoked {count} read API key(s).")


@admin.register(Game, site=admin_site)
class GameAdmin(admin.ModelAdmin):
    model = Game
    list_display = ["name", "home_team", "away_team", "start_datetime", "status", "is_ncaa", "featured", "is_carousel"]
    list_editable = ["featured", "is_carousel"]
    list_filter = ["status", "is_ncaa", "featured", "is_carousel", HasRankedTeamFilter, "start_datetime"]
    search_fields = ["name", "home_team__name", "away_team__name"]
    readonly_fields = ["espn_id", "created", "last_modified"]
    date_hierarchy = "start_datetime"
    
    fieldsets = (
        (
            "Game Information",
            {
                "fields": (
                    "espn_id",
                    "name",
                    "short_name",
                    "home_team",
                    "away_team",
                    "players",
                )
            },
        ),
        (
            "Timing",
            {
                "fields": (
                    "start_datetime",
                    "end_datetime",
                    "short_date",
                    "status",
                )
            },
        ),
        (
            "Streaming & Media",
            {
                "fields": (
                    "streaming_url",
                    "image_url",
                )
            },
        ),
        (
            "Metadata",
            {
                "fields": (
                    "network_name",
                    "sport_name",
                    "league_name",
                    "is_ncaa",
                    "featured",
                    "is_carousel",
                )
            },
        ),
        (
            "System",
            {
                "classes": ("collapse",),
                "fields": ("active", "created", "last_modified"),
            },
        ),
    )
    
    filter_horizontal = ["players"]