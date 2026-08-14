from django.contrib import admin
from django.contrib.auth.models import User, Group
from .models import (
    HotSongRanking, NewSongRanking, RisingSongRanking, PopularIndexRanking,
    DailyHotRecord, SongSentimentStats, QQMusicComment, SingerInfo
)

admin.site.unregister(User)
admin.site.unregister(Group)

admin.site.site_header = "QQ音乐后台管理系统"        
admin.site.site_title = "QQ音乐后台管理系统"         

@admin.register(HotSongRanking)
@admin.register(NewSongRanking)
@admin.register(RisingSongRanking)
@admin.register(PopularIndexRanking)
class RankingAdmin(admin.ModelAdmin):
    list_display = ('song_name', 'singer_name', 'hot_score', 'play_count', 'rank', 'update_time')
    search_fields = ('song_name', 'singer_name', 'album_name')

@admin.register(QQMusicComment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('user_name', 'song_id', 'like_count', 'comment_time', 'created_at')
    search_fields = ('user_name', 'content')

@admin.register(DailyHotRecord)
class DailyHotRecordAdmin(admin.ModelAdmin):
    list_display = ('song_name', 'date', 'play_count', 'hot_level', 'growth_rate')
    search_fields = ('song_name', 'singer_name')
    def has_module_permission(self, request):
        return False

@admin.register(SongSentimentStats)
class SongSentimentStatsAdmin(admin.ModelAdmin):
    list_display = ('song_name', 'total_comments', 'positive_count', 'negative_count', 'neutral_count', 'analyzed_at')
    search_fields = ('song_name',)

@admin.register(SingerInfo)
class SingerInfoAdmin(admin.ModelAdmin):
    list_display = ('singer_name', 'fans_count', 'song_count', 'album_count', 'gender', 'area')
    search_fields = ('singer_name', 'other_name')
