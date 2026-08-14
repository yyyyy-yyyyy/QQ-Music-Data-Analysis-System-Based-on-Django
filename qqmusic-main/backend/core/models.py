from django.db import models


# ==================== 四大榜单独立存储模型 ====================

class HotSongRanking(models.Model):
    """热歌榜 - 独立存储"""
    song_id = models.CharField(max_length=50, unique=True, verbose_name="歌曲 ID")
    song_mid = models.CharField(max_length=50, blank=True, verbose_name="歌曲 MID")
    song_name = models.CharField(max_length=255, verbose_name="歌曲名称")
    singer_id = models.CharField(max_length=50, blank=True, verbose_name="歌手 ID")
    singer_mid = models.CharField(max_length=50, blank=True, verbose_name="歌手 MID")
    singer_name = models.CharField(max_length=255, verbose_name="歌手名称")
    album_id = models.CharField(max_length=50, blank=True, verbose_name="专辑 ID")
    album_mid = models.CharField(max_length=50, blank=True, verbose_name="专辑 MID")
    album_name = models.CharField(max_length=255, verbose_name="专辑名称")
    play_count = models.BigIntegerField(default=0, verbose_name="播放量")
    favorite_count = models.BigIntegerField(default=0, verbose_name="收藏数")
    share_count = models.BigIntegerField(default=0, verbose_name="分享数")
    comment_count = models.BigIntegerField(default=0, verbose_name="评论数")
    hot_score = models.FloatField(default=0.0, verbose_name="热度评分")
    rank_change = models.IntegerField(default=0, verbose_name="排名变化")
    rank = models.IntegerField(default=0, verbose_name="当前排名")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    update_time = models.DateTimeField(verbose_name="更新时间")

    class Meta:
        db_table = 'hot_song_ranking'
        verbose_name = "热歌榜"
        verbose_name_plural = verbose_name
        ordering = ['rank']

    def __str__(self):
        return f"{self.song_name} - 排名{self.rank}"


class NewSongRanking(models.Model):
    """新歌榜 - 独立存储"""
    song_id = models.CharField(max_length=50, unique=True, verbose_name="歌曲 ID")
    song_mid = models.CharField(max_length=50, blank=True, verbose_name="歌曲 MID")
    song_name = models.CharField(max_length=255, verbose_name="歌曲名称")
    singer_id = models.CharField(max_length=50, blank=True, verbose_name="歌手 ID")
    singer_mid = models.CharField(max_length=50, blank=True, verbose_name="歌手 MID")
    singer_name = models.CharField(max_length=255, verbose_name="歌手名称")
    album_id = models.CharField(max_length=50, blank=True, verbose_name="专辑 ID")
    album_mid = models.CharField(max_length=50, blank=True, verbose_name="专辑 MID")
    album_name = models.CharField(max_length=255, verbose_name="专辑名称")
    play_count = models.BigIntegerField(default=0, verbose_name="播放量")
    favorite_count = models.BigIntegerField(default=0, verbose_name="收藏数")
    share_count = models.BigIntegerField(default=0, verbose_name="分享数")
    comment_count = models.BigIntegerField(default=0, verbose_name="评论数")
    hot_score = models.FloatField(default=0.0, verbose_name="热度评分")
    rank_change = models.IntegerField(default=0, verbose_name="排名变化")
    rank = models.IntegerField(default=0, verbose_name="当前排名")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    update_time = models.DateTimeField(verbose_name="更新时间")

    class Meta:
        db_table = 'new_song_ranking'
        verbose_name = "新歌榜"
        verbose_name_plural = verbose_name
        ordering = ['rank']

    def __str__(self):
        return f"{self.song_name} - 排名{self.rank}"


class RisingSongRanking(models.Model):
    """网络歌曲榜 - 独立存储"""
    song_id = models.CharField(max_length=50, unique=True, verbose_name="歌曲 ID")
    song_mid = models.CharField(max_length=50, blank=True, verbose_name="歌曲 MID")
    song_name = models.CharField(max_length=255, verbose_name="歌曲名称")
    singer_id = models.CharField(max_length=50, blank=True, verbose_name="歌手 ID")
    singer_mid = models.CharField(max_length=50, blank=True, verbose_name="歌手 MID")
    singer_name = models.CharField(max_length=255, verbose_name="歌手名称")
    album_id = models.CharField(max_length=50, blank=True, verbose_name="专辑 ID")
    album_mid = models.CharField(max_length=50, blank=True, verbose_name="专辑 MID")
    album_name = models.CharField(max_length=255, verbose_name="专辑名称")
    play_count = models.BigIntegerField(default=0, verbose_name="播放量")
    favorite_count = models.BigIntegerField(default=0, verbose_name="收藏数")
    share_count = models.BigIntegerField(default=0, verbose_name="分享数")
    comment_count = models.BigIntegerField(default=0, verbose_name="评论数")
    hot_score = models.FloatField(default=0.0, verbose_name="热度评分")
    rank_change = models.IntegerField(default=0, verbose_name="排名变化")
    rank = models.IntegerField(default=0, verbose_name="当前排名")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    update_time = models.DateTimeField(verbose_name="更新时间")

    class Meta:
        db_table = 'rising_song_ranking'
        verbose_name = "网络歌曲榜"
        verbose_name_plural = verbose_name
        ordering = ['rank']

    def __str__(self):
        return f"{self.song_name} - 排名{self.rank}"


class PopularIndexRanking(models.Model):
    """影视金曲榜 - 独立存储"""
    song_id = models.CharField(max_length=50, unique=True, verbose_name="歌曲 ID")
    song_mid = models.CharField(max_length=50, blank=True, verbose_name="歌曲 MID")
    song_name = models.CharField(max_length=255, verbose_name="歌曲名称")
    singer_id = models.CharField(max_length=50, blank=True, verbose_name="歌手 ID")
    singer_mid = models.CharField(max_length=50, blank=True, verbose_name="歌手 MID")
    singer_name = models.CharField(max_length=255, verbose_name="歌手名称")
    album_id = models.CharField(max_length=50, blank=True, verbose_name="专辑 ID")
    album_mid = models.CharField(max_length=50, blank=True, verbose_name="专辑 MID")
    album_name = models.CharField(max_length=255, verbose_name="专辑名称")
    play_count = models.BigIntegerField(default=0, verbose_name="播放量")
    favorite_count = models.BigIntegerField(default=0, verbose_name="收藏数")
    share_count = models.BigIntegerField(default=0, verbose_name="分享数")
    comment_count = models.BigIntegerField(default=0, verbose_name="评论数")
    hot_score = models.FloatField(default=0.0, verbose_name="热度评分")
    rank_change = models.IntegerField(default=0, verbose_name="排名变化")
    rank = models.IntegerField(default=0, verbose_name="当前排名")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    update_time = models.DateTimeField(verbose_name="更新时间")

    class Meta:
        db_table = 'popular_index_ranking'
        verbose_name = "影视金曲榜"
        verbose_name_plural = verbose_name
        ordering = ['rank']

    def __str__(self):
        return f"{self.song_name} - 排名{self.rank}"


# ==================== 热度分析数据模型 ====================

class DailyHotRecord(models.Model):
    """每日热点记录表 - 播放量热点分析"""
    HOT_LEVEL_CHOICES = [
        ('normal', '一般'),
        ('hot', '热'),
        ('very_hot', '很热'),
        ('super_hot', '超热'),
    ]

    song_id = models.CharField(max_length=50, verbose_name="歌曲 ID")
    song_name = models.CharField(max_length=255, verbose_name="歌曲名称")
    singer_name = models.CharField(max_length=255, verbose_name="歌手名称")
    date = models.DateField(verbose_name="日期")
    play_count = models.BigIntegerField(default=0, verbose_name="播放量")
    moving_avg_3d = models.FloatField(default=0.0, verbose_name="3 日滑动平均")
    moving_avg_7d = models.FloatField(default=0.0, verbose_name="7 日滑动平均")
    moving_avg_15d = models.FloatField(default=0.0, verbose_name="15 日滑动平均")
    growth_rate = models.FloatField(default=0.0, verbose_name="增长率")
    hot_level = models.CharField(max_length=20, choices=HOT_LEVEL_CHOICES, default='normal', verbose_name="热度等级")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")

    class Meta:
        db_table = 'daily_hot_record'
        verbose_name = "每日热点记录"
        verbose_name_plural = verbose_name
        ordering = ['-date', '-play_count']
        unique_together = ['song_id', 'date']
        indexes = [
            models.Index(fields=['date', 'hot_level']),
            models.Index(fields=['song_id', 'date']),
        ]

    def __str__(self):
        return f"{self.song_name} - {self.date} ({self.hot_level})"


class SongSentimentStats(models.Model):
    """歌曲情感统计表 - 评论情感分析"""
    song_id = models.CharField(max_length=50, unique=True, verbose_name="歌曲 ID")
    song_name = models.CharField(max_length=255, verbose_name="歌曲名称")
    total_comments = models.IntegerField(default=0, verbose_name="评论总数")
    positive_count = models.IntegerField(default=0, verbose_name="正面评论数")
    negative_count = models.IntegerField(default=0, verbose_name="负面情绪")
    neutral_count = models.IntegerField(default=0, verbose_name="中性评论数")
    positive_ratio = models.FloatField(default=0.0, verbose_name="正面比例")
    negative_ratio = models.FloatField(default=0.0, verbose_name="负面比例")
    neutral_ratio = models.FloatField(default=0.0, verbose_name="中性比例")
    average_confidence = models.FloatField(default=0.0, verbose_name="平均置信度")
    analyzed_at = models.DateTimeField(auto_now_add=True, verbose_name="分析时间")

    class Meta:
        db_table = 'song_sentiment_stats'
        verbose_name = "歌曲情感统计"
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.song_name} - 情感分析"


class QQMusicComment(models.Model):
    """QQ 音乐评论表"""
    comment_id = models.CharField(max_length=50, unique=True, verbose_name="评论 ID")
    song_id = models.CharField(max_length=50, verbose_name="歌曲 ID")
    user_id = models.CharField(max_length=50, verbose_name="用户 ID")
    user_name = models.CharField(max_length=100, verbose_name="用户名")
    content = models.TextField(verbose_name="评论内容")
    like_count = models.IntegerField(default=0, verbose_name="点赞数")
    reply_count = models.IntegerField(default=0, verbose_name="回复数")
    comment_time = models.CharField(max_length=50, verbose_name="评论时间")
    sentiment_label = models.CharField(max_length=20, blank=True, null=True, verbose_name="情感标签")
    sentiment_score = models.FloatField(blank=True, null=True, verbose_name="情感评分")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="采集时间")

    class Meta:
        db_table = 'qq_music_comment'
        verbose_name = "QQ 音乐评论"
        verbose_name_plural = verbose_name
        indexes = [models.Index(fields=['song_id']), models.Index(fields=['-like_count'])]

    def __str__(self):
        return f"{self.user_name}: {self.content[:20]}"


class SingerInfo(models.Model):
    """QQ 音乐歌手详细信息表"""
    SEX_CHOICES = [
        ('unknown', '未知'),
        ('male', '男'),
        ('female', '女'),
        ('group', '组合'),
    ]
    AREA_CHOICES = [
        ('all', '全部'),
        ('china', '内地'),
        ('taiwan', '台湾'),
        ('hk', '香港'),
        ('japan', '日本'),
        ('korea', '韩国'),
        ('america', '欧美'),
        ('other', '其他'),
    ]

    singer_id = models.CharField(max_length=50, unique=True, verbose_name="歌手 ID")
    singer_mid = models.CharField(max_length=50, unique=True, verbose_name="歌手 MID")
    singer_name = models.CharField(max_length=255, verbose_name="歌手名称")
    other_name = models.CharField(max_length=255, blank=True, verbose_name="英文名/别名")
    avatar = models.CharField(max_length=500, blank=True, verbose_name="头像 URL")
    background_image = models.CharField(max_length=500, blank=True, verbose_name="背景图 URL")
    gender = models.CharField(max_length=20, choices=SEX_CHOICES, default='unknown', verbose_name="性别")
    area = models.CharField(max_length=20, choices=AREA_CHOICES, default='all', verbose_name="地区")
    constellation = models.CharField(max_length=50, blank=True, verbose_name="星座")
    fans_count = models.BigIntegerField(default=0, verbose_name="粉丝数")
    song_count = models.IntegerField(default=0, verbose_name="歌曲数量")
    album_count = models.IntegerField(default=0, verbose_name="专辑数量")
    mv_count = models.IntegerField(default=0, verbose_name="MV 数量")
    hot_songs = models.JSONField(default=list, blank=True, null=True, verbose_name="热门歌曲")
    description = models.TextField(blank=True, verbose_name="简介")
    hot_score = models.FloatField(default=0.0, verbose_name="热度指数")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="创建时间")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        db_table = 'singer_info'
        verbose_name = "QQ 音乐歌手信息"
        verbose_name_plural = verbose_name
        ordering = ['-fans_count']
        indexes = [
            models.Index(fields=['singer_mid']),
            models.Index(fields=['gender']),
            models.Index(fields=['area']),
        ]

    def __str__(self):
        return self.singer_name
