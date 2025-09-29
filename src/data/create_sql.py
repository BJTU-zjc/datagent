#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
改进版游戏数据库创建脚本
基于游戏流程图完整设计数据库结构
"""

import sqlite3
import os
import json
import random
from datetime import datetime, timedelta

class ImprovedGameDatabaseCreator:
    def __init__(self, db_path="improved_game_database.db"):
        self.db_path = db_path
        self.conn = None
        
        # 完整的表结构定义
        self.tables = [
            # ===== 维度表 =====
            {
                'name': 'device_dim',
                'description': '设备维度表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS device_dim (
                    device_id BIGINT PRIMARY KEY,
                    model VARCHAR(100),
                    os VARCHAR(50),
                    os_version VARCHAR(50),
                    screen_resolution VARCHAR(20),
                    memory_gb INT,
                    storage_gb INT
                )
                '''
            },
            {
                'name': 'channel_dim',
                'description': '渠道维度表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS channel_dim (
                    channel_id BIGINT PRIMARY KEY,
                    channel_name VARCHAR(50),
                    channel_type VARCHAR(20), -- App Store, 官方, 第三方等
                    platform VARCHAR(20) -- iOS, Android, PC
                )
                '''
            },
            {
                'name': 'match_type_dim',
                'description': '对局类型维度表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS match_type_dim (
                    type_id INT PRIMARY KEY,
                    type_name VARCHAR(20), -- first_person, solo, duo, squad
                    max_players INT,
                    is_ranked BOOLEAN
                )
                '''
            },
            {
                'name': 'activity_dim',
                'description': '活动维度表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS activity_dim (
                    activity_id BIGINT PRIMARY KEY,
                    activity_name VARCHAR(100),
                    activity_type VARCHAR(50), -- 限时活动, 日常任务, 皮肤活动等
                    start_time DATETIME,
                    end_time DATETIME,
                    reward_info TEXT
                )
                '''
            },
            {
                'name': 'item_dim',
                'description': '道具维度表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS item_dim (
                    item_id BIGINT PRIMARY KEY,
                    item_name VARCHAR(100),
                    item_type VARCHAR(50), -- 武器, 皮肤, 道具, 货币等
                    rarity VARCHAR(20), -- 普通, 稀有, 史诗, 传说
                    category VARCHAR(50) -- AK47皮肤, M4A1皮肤, AWP皮肤等
                )
                '''
            },
            
            # ===== 主表 =====
            {
                'name': 'player',
                'description': '玩家主表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS player (
                    player_id BIGINT PRIMARY KEY,
                    register_time DATETIME,
                    channel_id BIGINT,
                    device_id BIGINT,
                    status TINYINT, -- 1正常, 2封禁, 3注销
                    risk_level TINYINT, -- 0正常, 1可疑, 2高风险
                    FOREIGN KEY (channel_id) REFERENCES channel_dim(channel_id),
                    FOREIGN KEY (device_id) REFERENCES device_dim(device_id)
                )
                '''
            },
            {
                'name': 'account',
                'description': '账号表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS account (
                    account_id BIGINT PRIMARY KEY,
                    player_id BIGINT,
                    create_time DATETIME,
                    status TINYINT,
                    vip_level INT DEFAULT 0,
                    total_recharge DECIMAL(10,2) DEFAULT 0,
                    FOREIGN KEY (player_id) REFERENCES player(player_id)
                )
                '''
            },
            {
                'name': 'character',
                'description': '角色表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS character (
                    character_id BIGINT PRIMARY KEY,
                    account_id BIGINT,
                    name VARCHAR(50),
                    level INT,
                    profession VARCHAR(50),
                    exp_points BIGINT DEFAULT 0,
                    create_time DATETIME,
                    FOREIGN KEY (account_id) REFERENCES account(account_id)
                )
                '''
            },
            
            # ===== 游戏外事件表 =====
            {
                'name': 'channel_exposure',
                'description': '渠道曝光事件表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS channel_exposure (
                    exposure_id BIGINT PRIMARY KEY,
                    channel_id BIGINT,
                    device_id BIGINT,
                    exposure_time DATETIME,
                    ad_position VARCHAR(50),
                    FOREIGN KEY (channel_id) REFERENCES channel_dim(channel_id),
                    FOREIGN KEY (device_id) REFERENCES device_dim(device_id)
                )
                '''
            },
            {
                'name': 'download_install',
                'description': '下载安装事件表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS download_install (
                    event_id BIGINT PRIMARY KEY,
                    device_id BIGINT,
                    channel_id BIGINT,
                    download_time DATETIME,
                    install_time DATETIME,
                    first_launch_time DATETIME,
                    FOREIGN KEY (device_id) REFERENCES device_dim(device_id),
                    FOREIGN KEY (channel_id) REFERENCES channel_dim(channel_id)
                )
                '''
            },
            {
                'name': 'device_crash',
                'description': '设备崩溃日志表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS device_crash (
                    crash_id BIGINT PRIMARY KEY,
                    device_id BIGINT,
                    account_id BIGINT,
                    crash_time DATETIME,
                    crash_reason TEXT,
                    game_scene VARCHAR(50), -- 主界面, 对局中, 加载中等
                    FOREIGN KEY (device_id) REFERENCES device_dim(device_id),
                    FOREIGN KEY (account_id) REFERENCES account(account_id)
                )
                '''
            },
            {
                'name': 'anti_cheat',
                'description': '风控反作弊表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS anti_cheat (
                    detection_id BIGINT PRIMARY KEY,
                    player_id BIGINT,
                    detection_time DATETIME,
                    cheat_type VARCHAR(50), -- 外挂, 刷分, 异常行为等
                    risk_score INT, -- 1-100风险评分
                    action_taken VARCHAR(50), -- 警告, 封禁, 无处理
                    FOREIGN KEY (player_id) REFERENCES player(player_id)
                )
                '''
            },
            
            # ===== 游戏内事件表 =====
            {
                'name': 'session_log',
                'description': '登录会话表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS session_log (
                    session_id BIGINT PRIMARY KEY,
                    account_id BIGINT,
                    login_time DATETIME,
                    logout_time DATETIME,
                    device_id BIGINT,
                    login_type VARCHAR(20), -- 自动登录, 手动登录
                    FOREIGN KEY (account_id) REFERENCES account(account_id),
                    FOREIGN KEY (device_id) REFERENCES device_dim(device_id)
                )
                ''',
                'indexes': [
                    'CREATE INDEX IF NOT EXISTS idx_session_account_login ON session_log(account_id, login_time)'
                ]
            },
            {
                'name': 'room_flow',
                'description': '房间流水表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS room_flow (
                    flow_id BIGINT PRIMARY KEY,
                    character_id BIGINT,
                    room_id VARCHAR(50),
                    enter_time DATETIME,
                    leave_time DATETIME,
                    room_type VARCHAR(20), -- 匹配房间, 自定义房间等
                    FOREIGN KEY (character_id) REFERENCES character(character_id)
                )
                '''
            },
            {
                'name': 'match_detail',
                'description': '对局详情表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS match_detail (
                    match_id BIGINT PRIMARY KEY,
                    character_id BIGINT,
                    match_type VARCHAR(20),
                    start_time DATETIME,
                    end_time DATETIME,
                    duration INT,
                    player_count INT,
                    rank_position INT, -- 排名
                    kills INT, -- 击杀数
                    damage_dealt BIGINT, -- 伤害值
                    match_result VARCHAR(20), -- 胜利, 失败, 平局
                    exp_gained INT, -- 获得经验
                    FOREIGN KEY (character_id) REFERENCES character(character_id)
                )
                ''',
                'indexes': [
                    'CREATE INDEX IF NOT EXISTS idx_match_type_start_time ON match_detail(match_type, start_time)'
                ]
            },
            {
                'name': 'payment_flow',
                'description': '充值流水表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS payment_flow (
                    payment_id BIGINT PRIMARY KEY,
                    account_id BIGINT,
                    amount DECIMAL(10,2),
                    currency VARCHAR(10),
                    payment_time DATETIME,
                    payment_type VARCHAR(20), -- 微信, 支付宝, AppStore等
                    payment_scene VARCHAR(50), -- 商城购买, 活动充值等
                    item_purchased VARCHAR(100), -- 购买的具体物品
                    FOREIGN KEY (account_id) REFERENCES account(account_id)
                )
                '''
            },
            {
                'name': 'social_interaction',
                'description': '社交互动表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS social_interaction (
                    interaction_id BIGINT PRIMARY KEY,
                    account_id BIGINT,
                    target_account_id BIGINT,
                    interaction_type VARCHAR(30), -- 加好友, 组队, 点赞, 分享等
                    interaction_time DATETIME,
                    content TEXT, -- 聊天内容、分享内容等
                    FOREIGN KEY (account_id) REFERENCES account(account_id)
                )
                '''
            },
            {
                'name': 'activity_participation',
                'description': '活动参与表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS activity_participation (
                    participation_id BIGINT PRIMARY KEY,
                    character_id BIGINT,
                    activity_id BIGINT,
                    participate_time DATETIME,
                    completion_status VARCHAR(20), -- 进行中, 已完成, 已放弃
                    progress_value INT, -- 进度值
                    rewards_received TEXT, -- JSON格式的奖励信息
                    FOREIGN KEY (character_id) REFERENCES character(character_id),
                    FOREIGN KEY (activity_id) REFERENCES activity_dim(activity_id)
                )
                '''
            },
            {
                'name': 'item_transaction',
                'description': '道具交易表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS item_transaction (
                    transaction_id BIGINT PRIMARY KEY,
                    character_id BIGINT,
                    item_id BIGINT,
                    transaction_type VARCHAR(20), -- 获得, 消耗, 购买, 出售
                    quantity INT,
                    transaction_time DATETIME,
                    source VARCHAR(50), -- 活动奖励, 商城购买, 对局奖励等
                    FOREIGN KEY (character_id) REFERENCES character(character_id),
                    FOREIGN KEY (item_id) REFERENCES item_dim(item_id)
                )
                '''
            },
            {
                'name': 'guild_activity',
                'description': '公会活动表',
                'sql': '''
                CREATE TABLE IF NOT EXISTS guild_activity (
                    activity_id BIGINT PRIMARY KEY,
                    guild_id BIGINT,
                    character_id BIGINT,
                    activity_type VARCHAR(50), -- 公会战, 公会任务等
                    activity_time DATETIME,
                    contribution_points INT, -- 贡献值
                    FOREIGN KEY (character_id) REFERENCES character(character_id)
                )
                '''
            }
        ]

    def connect_database(self):
        """连接数据库"""
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.execute("PRAGMA foreign_keys = ON")
            print(f"✅ 已连接到数据库: {self.db_path}")
            return True
        except Exception as e:
            print(f"❌ 连接数据库失败: {e}")
            return False

    def create_tables(self):
        """创建所有表"""
        if not self.conn:
            return False
        
        try:
            cursor = self.conn.cursor()
            
            for table_info in self.tables:
                cursor.execute(table_info['sql'])
                print(f"✅ 创建表: {table_info['name']} - {table_info['description']}")
                
                if 'indexes' in table_info:
                    for index_sql in table_info['indexes']:
                        cursor.execute(index_sql)
                        print(f"  📝 创建索引")
            
            self.conn.commit()
            print("\n🎉 所有表创建完成！")
            return True
            
        except Exception as e:
            print(f"❌ 创建表时出错: {e}")
            self.conn.rollback()
            return False

    def insert_dimension_data(self):
        """插入维度表数据"""
        cursor = self.conn.cursor()
        
        # 设备维度数据
        devices = [
            (1, 'iPhone 14 Pro', 'iOS', '16.0', '1179x2556', 6, 128),
            (2, 'iPhone 13', 'iOS', '15.7', '1170x2532', 4, 128),
            (3, 'Samsung Galaxy S23', 'Android', '13.0', '1080x2340', 8, 256),
            (4, 'Xiaomi 13', 'Android', '13.0', '1080x2400', 8, 256),
            (5, 'Huawei P50', 'HarmonyOS', '3.0', '1080x2340', 8, 128),
            (6, 'iPad Pro 11', 'iPadOS', '16.0', '1668x2388', 8, 256),
            (7, 'OPPO Find X5', 'Android', '12.0', '1080x2400', 12, 256),
            (8, 'vivo X90', 'Android', '13.0', '1080x2400', 12, 256)
        ]
        cursor.executemany("INSERT OR IGNORE INTO device_dim VALUES (?, ?, ?, ?, ?, ?, ?)", devices)
        
        # 渠道维度数据
        channels = [
            (1, 'App Store', 'official', 'iOS'),
            (2, 'Google Play', 'official', 'Android'),
            (3, '官方网站', 'official', 'PC'),
            (4, 'Steam', 'official', 'PC'),
            (5, 'TapTap', 'third_party', 'Android'),
            (6, '华为应用市场', 'third_party', 'Android'),
            (7, '小米应用商店', 'third_party', 'Android'),
            (8, 'OPPO软件商店', 'third_party', 'Android'),
            (9, '微信小游戏', 'social', 'WeChat'),
            (10, 'QQ游戏', 'social', 'QQ')
        ]
        cursor.executemany("INSERT OR IGNORE INTO channel_dim VALUES (?, ?, ?, ?)", channels)
        
        # 对局类型维度数据
        match_types = [
            (1, 'first_person', 16, True),
            (2, 'solo', 1, True),
            (3, 'duo', 2, True),
            (4, 'squad', 4, True),
            (5, 'team_deathmatch', 10, False),
            (6, 'capture_flag', 12, False)
        ]
        cursor.executemany("INSERT OR IGNORE INTO match_type_dim VALUES (?, ?, ?, ?)", match_types)
        
        # 活动维度数据
        activities = [
            (1, '春节限时活动', '节日活动', '2024-03-26 00:00:00', '2024-04-03 23:59:59', 
             json.dumps({"type": "限时皮肤", "items": ["龙年AK47", "新春M4A1", "节日AWP"]})),
            (2, '枪械皮肤大赏', '皮肤活动', '2024-05-28 00:00:00', '2024-06-05 23:59:59',
             json.dumps({"type": "皮肤抽奖", "rarity": ["普通", "稀有", "史诗", "传说"], "weapons": ["AK47", "M4A1", "AWP", "手枪"]})),
            (3, '每日签到', '日常任务', '2024-01-01 00:00:00', '2024-12-31 23:59:59',
             json.dumps({"type": "签到奖励", "rewards": ["金币", "经验", "道具"]})),
            (4, '排位赛季', '竞技活动', '2024-03-01 00:00:00', '2024-05-31 23:59:59',
             json.dumps({"type": "赛季奖励", "ranks": ["青铜", "白银", "黄金", "铂金", "钻石"]}))
        ]
        cursor.executemany("INSERT OR IGNORE INTO activity_dim VALUES (?, ?, ?, ?, ?, ?)", activities)
        
        # 道具维度数据
        items = [
            (1, 'AK47-龙鳞', '武器皮肤', '传说', 'AK47皮肤'),
            (2, 'M4A1-极地迷彩', '武器皮肤', '史诗', 'M4A1皮肤'),
            (3, 'AWP-龙狙', '武器皮肤', '传说', 'AWP皮肤'),
            (4, '手雷皮肤-烈焰', '投掷物皮肤', '稀有', '手雷皮肤'),
            (5, '金币', '游戏币', '普通', '货币'),
            (6, '钻石', '充值币', '普通', '货币'),
            (7, '经验加速卡', '道具', '普通', '增益道具'),
            (8, '复活币', '道具', '稀有', '功能道具'),
            (9, '角色皮肤-特工', '角色皮肤', '史诗', '角色外观'),
            (10, '降落伞-彩虹', '功能皮肤', '稀有', '降落伞皮肤')
        ]
        cursor.executemany("INSERT OR IGNORE INTO item_dim VALUES (?, ?, ?, ?, ?)", items)

    def generate_game_data(self):
        """生成游戏数据"""
        cursor = self.conn.cursor()
        
        # 生成两个时间段的数据
        period1 = (datetime(2024, 3, 26), datetime(2024, 4, 3))
        period2 = (datetime(2024, 5, 28), datetime(2024, 6, 5))
        
        player_id = 1001
        account_id = 2001  
        character_id = 3001
        
        for period_num, (start_date, end_date) in enumerate([period1, period2], 1):
            print(f"🔄 生成第{period_num}时段数据 ({start_date.date()} 到 {end_date.date()})")
            
            # 每个时段生成100个玩家
            for i in range(100):
                # 玩家注册时间
                register_time = start_date + timedelta(
                    seconds=random.randint(0, int((end_date - start_date).total_seconds()))
                )
                
                # 创建玩家
                cursor.execute(
                    "INSERT OR IGNORE INTO player VALUES (?, ?, ?, ?, ?, ?)",
                    (player_id, register_time.strftime('%Y-%m-%d %H:%M:%S'), 
                     random.randint(1, 10), random.randint(1, 8), 1, 0)
                )
                
                # 创建账号
                total_recharge = random.choice([0, 0, 0, 10, 30, 50, 100, 200, 500]) # 大部分免费玩家
                vip_level = 0 if total_recharge == 0 else min(total_recharge // 50 + 1, 10)
                cursor.execute(
                    "INSERT OR IGNORE INTO account VALUES (?, ?, ?, ?, ?, ?)",
                    (account_id, player_id, register_time.strftime('%Y-%m-%d %H:%M:%S'), 
                     1, vip_level, total_recharge)
                )
                
                # 创建角色
                professions = ['狙击手', '突击兵', '医疗兵', '工程师', '侦察兵', '重装兵']
                cursor.execute(
                    "INSERT OR IGNORE INTO character VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (character_id, account_id, f'玩家{player_id}', 
                     random.randint(1, 50), random.choice(professions),
                     random.randint(0, 50000), register_time.strftime('%Y-%m-%d %H:%M:%S'))
                )
                
                # 生成游戏行为数据
                self.generate_player_behaviors(character_id, account_id, start_date, end_date)
                
                player_id += 1
                account_id += 1
                character_id += 1
        
        self.conn.commit()
        print("✅ 游戏数据生成完成")

    def generate_player_behaviors(self, character_id, account_id, start_date, end_date):
        """为单个玩家生成行为数据"""
        cursor = self.conn.cursor()
        
        # 生成登录会话
        login_sessions = random.randint(5, 25)  # 每个玩家5-25次登录
        
        session_id = int(str(character_id) + '0001')
        
        for session in range(login_sessions):
            login_time = start_date + timedelta(
                seconds=random.randint(0, int((end_date - start_date).total_seconds()))
            )
            logout_time = login_time + timedelta(minutes=random.randint(15, 240))
            
            cursor.execute(
                "INSERT OR IGNORE INTO session_log VALUES (?, ?, ?, ?, ?, ?)",
                (session_id, account_id, login_time.strftime('%Y-%m-%d %H:%M:%S'),
                 logout_time.strftime('%Y-%m-%d %H:%M:%S'), random.randint(1, 8), '手动登录')
            )
            
            # 在每次登录期间生成对局
            matches_per_session = random.randint(1, 8)
            for match in range(matches_per_session):
                self.generate_match_data(character_id, login_time, logout_time)
            
            # 生成社交互动
            if random.random() < 0.3:  # 30%概率产生社交行为
                self.generate_social_interaction(account_id, login_time)
            
            # 生成活动参与
            if random.random() < 0.4:  # 40%概率参与活动
                self.generate_activity_participation(character_id, login_time)
            
            session_id += 1

    def generate_match_data(self, character_id, login_time, logout_time):
        """生成对局数据"""
        cursor = self.conn.cursor()
        
        match_id = int(str(character_id) + str(random.randint(1000, 9999)))
        
        # 随机选择对局类型
        match_types = ['first_person', 'solo', 'duo', 'squad', 'team_deathmatch']
        match_type = random.choice(match_types)
        
        # 对局时间在登录期间
        match_start = login_time + timedelta(minutes=random.randint(0, 120))
        if match_start > logout_time:
            match_start = login_time + timedelta(minutes=5)
        
        duration = random.randint(300, 1800)  # 5-30分钟
        match_end = match_start + timedelta(seconds=duration)
        
        # 根据对局类型设置玩家数量
        player_counts = {
            'first_person': random.randint(12, 16),
            'solo': 1, 'duo': 2, 'squad': 4,
            'team_deathmatch': random.randint(8, 12)
        }
        player_count = player_counts.get(match_type, 1)
        
        # 随机生成对局结果
        rank_position = random.randint(1, max(player_count, 16))
        kills = max(0, random.randint(-2, 15))  # 可能为0
        damage_dealt = kills * random.randint(80, 120) + random.randint(0, 500)
        
        results = ['胜利', '失败', '平局']
        weights = [0.3, 0.6, 0.1]  # 胜利30%, 失败60%, 平局10%
        match_result = random.choices(results, weights=weights)[0]
        
        exp_gained = max(10, duration // 10 + kills * 20 + (100 if match_result == '胜利' else 0))
        
        cursor.execute(
            "INSERT OR IGNORE INTO match_detail VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (match_id, character_id, match_type,
             match_start.strftime('%Y-%m-%d %H:%M:%S'),
             match_end.strftime('%Y-%m-%d %H:%M:%S'),
             duration, player_count, rank_position, kills, damage_dealt, match_result, exp_gained)
        )

    def generate_social_interaction(self, account_id, interaction_time):
        """生成社交互动数据"""
        cursor = self.conn.cursor()
        
        interaction_id = int(str(account_id) + str(random.randint(100, 999)))
        target_account_id = random.randint(2001, 2200)  # 随机目标账号
        
        interaction_types = ['加好友', '组队邀请', '点赞', '分享战绩', '语音聊天', '文字聊天']
        interaction_type = random.choice(interaction_types)
        
        contents = {
            '加好友': '添加好友请求',
            '组队邀请': '邀请组队开黑',
            '点赞': '为好友点赞',
            '分享战绩': '分享精彩击杀',
            '语音聊天': '语音通话时长30秒',
            '文字聊天': '发送文字消息'
        }
        content = contents.get(interaction_type, '')
        
        cursor.execute(
            "INSERT OR IGNORE INTO social_interaction VALUES (?, ?, ?, ?, ?, ?)",
            (interaction_id, account_id, target_account_id, interaction_type,
             interaction_time.strftime('%Y-%m-%d %H:%M:%S'), content)
        )

    def generate_activity_participation(self, character_id, participate_time):
        """生成活动参与数据"""
        cursor = self.conn.cursor()
        
        participation_id = int(str(character_id) + str(random.randint(10, 99)))
        
        # 根据时间选择活动
        if participate_time.month == 3 or participate_time.month == 4:
            activity_id = random.choice([1, 3, 4])  # 春节活动、签到、排位
        else:
            activity_id = random.choice([2, 3, 4])  # 皮肤活动、签到、排位
        
        completion_statuses = ['进行中', '已完成', '已放弃']
        weights = [0.3, 0.6, 0.1]
        completion_status = random.choices(completion_statuses, weights=weights)[0]
        
        progress_value = random.randint(0, 100) if completion_status == '进行中' else (100 if completion_status == '已完成' else random.randint(0, 50))
        
        # 根据活动类型生成奖励
        if completion_status == '已完成':
            if activity_id == 1:  # 春节活动
                rewards = {"皮肤": "龙年AK47", "金币": 1000, "经验": 500}
            elif activity_id == 2:  # 皮肤活动
                rewards = {"皮肤": random.choice(["AK47皮肤", "M4A1皮肤", "AWP皮肤"]), "稀有度": random.choice(["普通", "稀有", "史诗"])}
            else:
                rewards = {"金币": random.randint(100, 500), "经验": random.randint(50, 200)}
        else:
            rewards = {}
        
        cursor.execute(
            "INSERT OR IGNORE INTO activity_participation VALUES (?, ?, ?, ?, ?, ?, ?)",
            (participation_id, character_id, activity_id,
             participate_time.strftime('%Y-%m-%d %H:%M:%S'),
             completion_status, progress_value, json.dumps(rewards))
        )

    def generate_sample_queries(self):
        """生成示例查询"""
        queries = {
            "两个时间段对局类型统计": """
            SELECT 
                CASE 
                    WHEN start_time BETWEEN '2024-03-26' AND '2024-04-03' THEN '第一时段(3.26-4.3)'
                    WHEN start_time BETWEEN '2024-05-28' AND '2024-06-05' THEN '第二时段(5.28-6.5)'
                END as 时间段,
                match_type as 对局类型,
                COUNT(DISTINCT character_id) as 对局人数,
                COUNT(*) as 对局次数,
                ROUND(AVG(duration), 2) as 平均时长秒,
                ROUND(AVG(kills), 2) as 平均击杀数,
                COUNT(CASE WHEN match_result = '胜利' THEN 1 END) as 胜利次数,
                ROUND(COUNT(CASE WHEN match_result = '胜利' THEN 1 END) * 100.0 / COUNT(*), 2) as 胜率百分比
            FROM match_detail 
            WHERE (start_time BETWEEN '2024-03-26' AND '2024-04-03')
               OR (start_time BETWEEN '2024-05-28' AND '2024-06-05')
            GROUP BY 时间段, match_type
            ORDER BY 时间段, 对局类型
            """,
            
            "每日对局详细数据": """
            SELECT 
                DATE(start_time) as 游戏日期,
                match_type as 对局类型,
                COUNT(DISTINCT character_id) as 对局人数,
                COUNT(*) as 对局次数,
                ROUND(AVG(duration), 2) as 平均对局时长,
                COUNT(CASE WHEN duration >= 600 THEN 1 END) as 游戏次留,
                COUNT(CASE WHEN duration >= 1200 THEN 1 END) as 七留,
                ROUND(AVG(kills), 2) as 平均击杀,
                ROUND(COUNT(CASE WHEN match_result = '胜利' THEN 1 END) * 100.0 / COUNT(*), 2) as 胜率
            FROM match_detail 
            WHERE start_time BETWEEN '2024-03-26' AND '2024-06-05'
            GROUP BY DATE(start_time), match_type
            ORDER BY 游戏日期, 对局类型
            """,
            
            "活动皮肤奖品分布": """
            SELECT 
                ad.activity_name as 活动名称,
                JSON_EXTRACT(ap.rewards_received, '$.皮肤') as 皮肤名称,
                JSON_EXTRACT(ap.rewards_received, '$.稀有度') as 稀有度,
                COUNT(*) as 获得人数,
                ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM activity_participation WHERE activity_id = ap.activity_id AND completion_status = '已完成'), 2) as 获得比例
            FROM activity_participation ap
            JOIN activity_dim ad ON ap.activity_id = ad.activity_id
            WHERE ap.completion_status = '已完成' 
              AND JSON_EXTRACT(ap.rewards_received, '$.皮肤') IS NOT NULL
              AND ad.activity_type LIKE '%皮肤%'
            GROUP BY ad.activity_name, JSON_EXTRACT(ap.rewards_received, '$.皮肤'), JSON_EXTRACT(ap.rewards_received, '$.稀有度')
            ORDER BY 活动名称, 获得人数 DESC
            """,
            
            "玩家留存分析": """
            SELECT 
                cd.channel_name as 渠道名称,
                COUNT(DISTINCT p.player_id) as 注册玩家数,
                COUNT(DISTINCT CASE 
                    WHEN EXISTS(
                        SELECT 1 FROM session_log sl 
                        JOIN account a ON sl.account_id = a.account_id 
                        WHERE a.player_id = p.player_id 
                        AND sl.login_time > datetime(p.register_time, '+1 day')
                        AND sl.login_time <= datetime(p.register_time, '+2 day')
                    ) THEN p.player_id 
                END) as 次日留存玩家,
                COUNT(DISTINCT CASE 
                    WHEN EXISTS(
                        SELECT 1 FROM session_log sl 
                        JOIN account a ON sl.account_id = a.account_id 
                        WHERE a.player_id = p.player_id 
                        AND sl.login_time > datetime(p.register_time, '+7 day')
                        AND sl.login_time <= datetime(p.register_time, '+8 day')
                    ) THEN p.player_id 
                END) as 七日留存玩家
            FROM player p
            JOIN channel_dim cd ON p.channel_id = cd.channel_id
            WHERE p.register_time BETWEEN '2024-03-26' AND '2024-06-05'
            GROUP BY cd.channel_name
            ORDER BY 注册玩家数 DESC
            """
        }
        return queries

    def show_database_info(self):
        """显示数据库信息"""
        if not self.conn:
            return
        
        try:
            cursor = self.conn.cursor()
            
            print("\n" + "="*80)
            print("📊 改进版游戏数据库信息")
            print("="*80)
            
            # 显示表信息
            print("\n📋 数据表统计:")
            total_rows = 0
            for table_info in self.tables:
                table_name = table_info['name']
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                row_count = cursor.fetchone()[0]
                total_rows += row_count
                print(f"  🔸 {table_name:<25} ({table_info['description']:<15}) - {row_count:>8} 行")
            
            print(f"\n📊 总数据量: {total_rows:,} 行")
            
            # 执行示例查询
            print("\n📈 示例统计查询结果:")
            queries = self.generate_sample_queries()
            
            for query_name, query_sql in list(queries.items())[:2]:  # 只显示前两个查询
                print(f"\n🔹 {query_name}:")
                try:
                    cursor.execute(query_sql)
                    results = cursor.fetchall()
                    if results:
                        column_names = [desc[0] for desc in cursor.description]
                        print(f"   📋 查询到 {len(results)} 行结果")
                        print(f"   📋 列名: {', '.join(column_names)}")
                        # 显示前5行结果
                        for i, row in enumerate(results[:5]):
                            print(f"   📄 {i+1}: {row}")
                        if len(results) > 5:
                            print(f"   ... 还有 {len(results)-5} 行数据")
                    else:
                        print("   ❌ 无查询结果")
                except Exception as e:
                    print(f"   ❌ 查询出错: {e}")
                
        except Exception as e:
            print(f"❌ 获取数据库信息时出错: {e}")

    def close_connection(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            print("\n🔒 数据库连接已关闭")

    def create_complete_database(self, include_sample_data=True):
        """创建完整数据库"""
        print("🚀 开始创建改进版游戏数据库...")
        print("🎮 基于完整游戏流程图设计")
        print(f"📍 数据库路径: {os.path.abspath(self.db_path)}")
        
        if not self.connect_database():
            return False
        
        if not self.create_tables():
            self.close_connection()
            return False
        
        if include_sample_data:
            print("\n📊 插入维度数据...")
            self.insert_dimension_data()
            print("✅ 维度数据插入完成")
            
            print("\n🎯 生成游戏行为数据...")
            self.generate_game_data()
        
        self.show_database_info()
        self.close_connection()
        
        print(f"\n🎉 改进版数据库创建完成！")
        print(f"📁 文件位置: {os.path.abspath(self.db_path)}")
        print("🎮 包含完整的游戏内外流程数据")
        print("📈 支持复杂的Text-to-SQL分析场景")
        return True


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='创建改进版游戏数据库')
    parser.add_argument('--db-path', default='improved_game_database.db', help='数据库文件路径')
    parser.add_argument('--no-sample-data', action='store_true', help='不插入示例数据')
    
    args = parser.parse_args()
    
    creator = ImprovedGameDatabaseCreator(args.db_path)
    success = creator.create_complete_database(
        include_sample_data=not args.no_sample_data
    )
    
    if success:
        print("\n✨ 可以开始进行Text-to-SQL分析了！")
        print("💡 支持复杂的游戏运营分析查询")
        return 0
    else:
        print("\n❌ 数据库创建失败！")
        return 1


if __name__ == "__main__":
    exit(main())