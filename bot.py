import os
import asyncio
import time
import json
import discord
from discord.ext import commands

# 设置权限
intents = discord.Intents.all()
bot = commands.Bot(command_prefix='!', intents=intents)

# ========== 配置文件路径 ==========
SETTINGS_FILE = "settings.json"
TICKETS_FILE = "tickets.json"
PANELS_FILE = "panels.json"
WELCOME_MSGS_FILE = "welcome_messages.json"
FAREWELL_MSGS_FILE = "farewell_messages.json"

# ========== 存储数据 ==========
active_tickets = {}
math_game_active = {}
ticket_panels = {}

# ========== 通用 JSON 函数 ==========
def load_json(file_path, default_data):
    if os.path.exists(file_path):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return default_data
    return default_data

def save_json(file_path, data):
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

# ========== 服务器设置函数 ==========
def get_guild_setting(guild_id, setting_name, default=False):
    guild_id_str = str(guild_id)
    if guild_id_str not in bot.settings:
        bot.settings[guild_id_str] = {
            "welcome_on": False,
            "farewell_on": False,
            "keyword_on": False,
            "welcome_channel": None,
            "farewell_channel": None
        }
        save_json(SETTINGS_FILE, bot.settings)
    return bot.settings[guild_id_str].get(setting_name, default)

def set_guild_setting(guild_id, setting_name, value):
    guild_id_str = str(guild_id)
    if guild_id_str not in bot.settings:
        bot.settings[guild_id_str] = {
            "welcome_on": False,
            "farewell_on": False,
            "keyword_on": False,
            "welcome_channel": None,
            "farewell_channel": None
        }
    bot.settings[guild_id_str][setting_name] = value
    save_json(SETTINGS_FILE, bot.settings)

# ========== 机器人启动 ==========
@bot.event
async def on_ready():
    await bot.tree.sync()
    
    # 加载所有数据
    bot.settings = load_json(SETTINGS_FILE, {})
    global ticket_panels, active_tickets
    ticket_panels = load_json(PANELS_FILE, {})
    active_tickets = load_json(TICKETS_FILE, {})
    bot.welcome_messages = load_json(WELCOME_MSGS_FILE, {})
    bot.farewell_messages = load_json(FAREWELL_MSGS_FILE, {})
    
    # 默认消息
    bot.default_welcome_message = "🎉 欢迎 {member} 加入 **{server}**！"
    bot.default_farewell_message = "👋 {member} 离开了 **{server}**，一路顺风！"
    
    print(f'✅ 机器人 {bot.user} 已上线！')
    print(f'📁 已加载 {len(bot.settings)} 个服务器的设置')
    print(f'🎫 已加载 {len(ticket_panels)} 个票务面板')
    print(f'📋 已加载 {len(active_tickets)} 个活跃票务')

# ========== 欢迎功能（支持按频道自定义消息） ==========
@bot.event
async def on_member_join(member):
    guild_id = member.guild.id
    if get_guild_setting(guild_id, "welcome_on", False):
        channel_id = get_guild_setting(guild_id, "welcome_channel", None)
        channel = member.guild.get_channel(channel_id) if channel_id else member.guild.system_channel
        if channel:
            # 获取消息模板（优先使用频道专属）
            channel_key = f"{guild_id}_{channel.id}"
            if channel_key in bot.welcome_messages:
                msg_template = bot.welcome_messages[channel_key]
            else:
                msg_template = bot.default_welcome_message
            
            msg = msg_template.replace("{member}", member.mention)
            msg = msg.replace("{server}", member.guild.name)
            msg = msg.replace("{member_name}", member.name)
            await channel.send(msg)

# ========== 告别功能（支持按频道自定义消息） ==========
@bot.event
async def on_member_remove(member):
    guild_id = member.guild.id
    if get_guild_setting(guild_id, "farewell_on", False):
        channel_id = get_guild_setting(guild_id, "farewell_channel", None)
        channel = member.guild.get_channel(channel_id) if channel_id else member.guild.system_channel
        if channel:
            # 获取消息模板（优先使用频道专属）
            channel_key = f"{guild_id}_{channel.id}"
            if channel_key in bot.farewell_messages:
                msg_template = bot.farewell_messages[channel_key]
            else:
                msg_template = bot.default_farewell_message
            
            msg = msg_template.replace("{member}", member.name)
            msg = msg.replace("{server}", member.guild.name)
            await channel.send(msg)

# ========== 整合后的欢迎/告别命令 ==========
@bot.tree.command(name="welcome", description="开启/关闭欢迎功能，或设置欢迎频道")
async def welcome(interaction: discord.Interaction, 频道: discord.TextChannel = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用这个命令！", ephemeral=True)
        return
    
    guild_id = interaction.guild.id
    
    if 频道:
        set_guild_setting(guild_id, "welcome_channel", 频道.id)
        set_guild_setting(guild_id, "welcome_on", True)
        await interaction.response.send_message(f"✅ 欢迎功能已开启，消息将发送到 {频道.mention}！", ephemeral=True)
        return
    
    current = get_guild_setting(guild_id, "welcome_on", False)
    new_value = not current
    set_guild_setting(guild_id, "welcome_on", new_value)
    
    channel_id = get_guild_setting(guild_id, "welcome_channel", None)
    channel_info = ""
    if channel_id:
        ch = interaction.guild.get_channel(channel_id)
        if ch:
            channel_info = f"（将发送到 {ch.mention}）"
    
    if new_value:
        await interaction.response.send_message(f"✅ 欢迎功能已开启 {channel_info}")
    else:
        await interaction.response.send_message(f"❌ 欢迎功能已关闭")

@bot.tree.command(name="farewell", description="开启/关闭告别功能，或设置告别频道")
async def farewell(interaction: discord.Interaction, 频道: discord.TextChannel = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用这个命令！", ephemeral=True)
        return
    
    guild_id = interaction.guild.id
    
    if 频道:
        set_guild_setting(guild_id, "farewell_channel", 频道.id)
        set_guild_setting(guild_id, "farewell_on", True)
        await interaction.response.send_message(f"✅ 告别功能已开启，消息将发送到 {频道.mention}！", ephemeral=True)
        return
    
    current = get_guild_setting(guild_id, "farewell_on", False)
    new_value = not current
    set_guild_setting(guild_id, "farewell_on", new_value)
    
    channel_id = get_guild_setting(guild_id, "farewell_channel", None)
    channel_info = ""
    if channel_id:
        ch = interaction.guild.get_channel(channel_id)
        if ch:
            channel_info = f"（将发送到 {ch.mention}）"
    
    if new_value:
        await interaction.response.send_message(f"✅ 告别功能已开启 {channel_info}")
    else:
        await interaction.response.send_message(f"❌ 告别功能已关闭")

@bot.tree.command(name="welcome_msg", description="设置欢迎消息 | 变量: {member}=@用户, {member_name}=用户名, {server}=服务器名")
async def welcome_msg(interaction: discord.Interaction, 消息: str, 频道: discord.TextChannel = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用这个命令！", ephemeral=True)
        return
    
    guild_id = interaction.guild.id
    
    if 频道:
        channel_key = f"{guild_id}_{频道.id}"
        bot.welcome_messages[channel_key] = 消息
        save_json(WELCOME_MSGS_FILE, bot.welcome_messages)
        await interaction.response.send_message(
            f"✅ 欢迎消息已设置！\n\n**频道：** {频道.mention}\n**新消息：**\n{消息}",
            ephemeral=True
        )
    else:
        bot.default_welcome_message = 消息
        await interaction.response.send_message(
            f"✅ 默认欢迎消息已更新！\n\n**新消息：**\n{消息}",
            ephemeral=True
        )

@bot.tree.command(name="farewell_msg", description="设置告别消息 | 变量: {member}=用户名, {server}=服务器名")
async def farewell_msg(interaction: discord.Interaction, 消息: str, 频道: discord.TextChannel = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用这个命令！", ephemeral=True)
        return
    
    guild_id = interaction.guild.id
    
    if 频道:
        channel_key = f"{guild_id}_{频道.id}"
        bot.farewell_messages[channel_key] = 消息
        save_json(FAREWELL_MSGS_FILE, bot.farewell_messages)
        await interaction.response.send_message(
            f"✅ 告别消息已设置！\n\n**频道：** {频道.mention}\n**新消息：**\n{消息}",
            ephemeral=True
        )
    else:
        bot.default_farewell_message = 消息
        await interaction.response.send_message(
            f"✅ 默认告别消息已更新！\n\n**新消息：**\n{消息}",
            ephemeral=True
        )

@bot.tree.command(name="welcome_status", description="查看本服务器欢迎/告别功能状态")
async def welcome_status(interaction: discord.Interaction):
    guild_id = interaction.guild.id
    welcome_on = get_guild_setting(guild_id, "welcome_on", False)
    farewell_on = get_guild_setting(guild_id, "farewell_on", False)
    keyword_on = get_guild_setting(guild_id, "keyword_on", False)
    
    welcome_channel_id = get_guild_setting(guild_id, "welcome_channel", None)
    farewell_channel_id = get_guild_setting(guild_id, "farewell_channel", None)
    
    welcome_ch = interaction.guild.get_channel(welcome_channel_id) if welcome_channel_id else None
    farewell_ch = interaction.guild.get_channel(farewell_channel_id) if farewell_channel_id else None
    
    status = f"""
📊 **本服务器功能状态**

**欢迎功能：** {"🟢 开启" if welcome_on else "🔴 关闭"}
**告别功能：** {"🟢 开启" if farewell_on else "🔴 关闭"}
**关键词检测：** {"🟢 开启" if keyword_on else "🔴 关闭"}

**欢迎频道：** {welcome_ch.mention if welcome_ch else "未设置（将使用系统频道）"}
**告别频道：** {farewell_ch.mention if farewell_ch else "未设置（将使用系统频道）"}
"""
    await interaction.response.send_message(status)

# ========== 关键词开关命令 ==========
@bot.tree.command(name="toggle_keyword", description="开启/关闭关键词回复（本服务器）")
async def toggle_keyword(interaction: discord.Interaction):
    guild_id = interaction.guild.id
    current = get_guild_setting(guild_id, "keyword_on", False)
    set_guild_setting(guild_id, "keyword_on", not current)
    await interaction.response.send_message(f"{'✅ 已开启' if not current else '❌ 已关闭'}关键词检测")

# ========== 票务系统 ==========
class TicketControlView(discord.ui.View):
    def __init__(self, channel_id: int, user_id: int, panel_title: str):
        super().__init__(timeout=None)
        self.channel_id = channel_id
        self.user_id = user_id
        self.panel_title = panel_title
    
    @discord.ui.button(label="🔒 关闭票务", style=discord.ButtonStyle.danger)
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ 只有创建者或管理员才能关闭！", ephemeral=True)
            return
        
        await interaction.response.send_message("🔒 票务已关闭，等待管理员删除...")
        
        panel_info = ticket_panels.get(self.panel_title, {})
        allowed_role_id = panel_info.get("allowed_role")
        admin_view = AdminDeleteView(self.channel_id, interaction.user.name, allowed_role_id)
        
        embed = discord.Embed(
            title="🛡️ 管理员控制面板",
            description=f"票务已被 {interaction.user.mention} 关闭。\n点击下方按钮永久删除。",
            color=discord.Color.orange()
        )
        await interaction.channel.send(embed=embed, view=admin_view)

class AdminDeleteView(discord.ui.View):
    def __init__(self, channel_id: int, requester_name: str, allowed_role_id: int = None):
        super().__init__(timeout=None)
        self.channel_id = channel_id
        self.requester_name = requester_name
        self.allowed_role_id = allowed_role_id
    
    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.guild_permissions.administrator:
            return True
        if self.allowed_role_id:
            role = interaction.guild.get_role(self.allowed_role_id)
            if role and role in interaction.user.roles:
                return True
        await interaction.response.send_message("❌ 你没有权限！", ephemeral=True)
        return False
    
    @discord.ui.button(label="🗑️ 永久删除票务", style=discord.ButtonStyle.danger)
    async def delete_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("🗑️ 票务将在5秒后删除...")
        channel = interaction.guild.get_channel(self.channel_id)
        if channel:
            await asyncio.sleep(5)
            await channel.delete()
            if str(self.channel_id) in active_tickets:
                del active_tickets[str(self.channel_id)]
                save_json(TICKETS_FILE, active_tickets)

class TicketButtonWithMessage(discord.ui.View):
    def __init__(self, button_text: str, panel_title: str, welcome_message: str, allowed_role: discord.Role = None):
        super().__init__(timeout=None)
        self.button_text = button_text
        self.panel_title = panel_title
        self.welcome_message = welcome_message
        self.allowed_role = allowed_role
    
    @discord.ui.button(label="", style=discord.ButtonStyle.primary)
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        unique_id = int(time.time())
        
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        
        if self.allowed_role:
            overwrites[self.allowed_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
        
        for role in interaction.guild.roles:
            if role.permissions.administrator:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
        
        safe_name = interaction.user.name[:20].replace(" ", "-")
        channel = await interaction.guild.create_text_channel(
            name=f"ticket-{safe_name}-{unique_id}",
            overwrites=overwrites
        )
        
        active_tickets[str(channel.id)] = {
            "user": interaction.user.id,
            "channel": channel.id,
            "panel_title": self.panel_title
        }
        save_json(TICKETS_FILE, active_tickets)
        
        welcome_msg = self.welcome_message.replace("{member}", interaction.user.mention)
        welcome_msg = welcome_msg.replace("{member_name}", interaction.user.name)
        
        embed = discord.Embed(title="🎫 票务系统", description=welcome_msg, color=discord.Color.green())
        control_view = TicketControlView(channel.id, interaction.user.id, self.panel_title)
        await channel.send(embed=embed, view=control_view)
        await interaction.response.send_message(f"✅ 票务频道已创建！{channel.mention}", ephemeral=True)

@bot.tree.command(name="ticket_create", description="创建票务面板（管理员）")
async def ticket_create(
    interaction: discord.Interaction,
    面板标题: str,
    频道: discord.TextChannel,
    描述: str,
    按钮文字: str = "🎫 创建票务",
    可查看角色: discord.Role = None,
    票务欢迎消息: str = "欢迎 {member}！\n请描述你的问题。\n\n点击下方「关闭票务」按钮关闭。"
):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用！", ephemeral=True)
        return
    
    if 面板标题 in ticket_panels:
        await interaction.response.send_message(f"❌ 票务面板 `{面板标题}` 已存在！", ephemeral=True)
        return
    
    embed = discord.Embed(title=面板标题, description=描述, color=discord.Color.blue())
    view = TicketButtonWithMessage(按钮文字, 面板标题, 票务欢迎消息, 可查看角色)
    for child in view.children:
        if isinstance(child, discord.ui.Button):
            child.label = 按钮文字
    
    sent_message = await 频道.send(embed=embed, view=view)
    
    ticket_panels[面板标题] = {
        "channel_id": 频道.id,
        "message_id": sent_message.id,
        "allowed_role": 可查看角色.id if 可查看角色 else None,
        "welcome_message": 票务欢迎消息
    }
    save_json(PANELS_FILE, ticket_panels)
    await interaction.response.send_message(f"✅ 票务面板 `{面板标题}` 已创建！", ephemeral=True)

@bot.tree.command(name="ticket_delete", description="删除票务面板及其所有票务（管理员）")
async def ticket_delete(interaction: discord.Interaction, 面板标题: str):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用！", ephemeral=True)
        return
    
    if 面板标题 not in ticket_panels:
        await interaction.response.send_message(f"❌ 找不到 `{面板标题}`！", ephemeral=True)
        return
    
    panel_info = ticket_panels[面板标题]
    try:
        channel = interaction.guild.get_channel(panel_info["channel_id"])
        if channel:
            message = await channel.fetch_message(panel_info["message_id"])
            await message.delete()
    except:
        pass
    
    deleted = 0
    for cid, info in list(active_tickets.items()):
        if info.get("panel_title") == 面板标题:
            try:
                ch = interaction.guild.get_channel(int(cid))
                if ch:
                    await ch.delete()
                    deleted += 1
            except:
                pass
            del active_tickets[cid]
    
    del ticket_panels[面板标题]
    save_json(PANELS_FILE, ticket_panels)
    save_json(TICKETS_FILE, active_tickets)
    await interaction.response.send_message(f"✅ 已删除！🗑️ 删除了 {deleted} 个票务。", ephemeral=True)

@bot.tree.command(name="ticket_panels", description="显示所有票务面板（管理员）")
async def ticket_panels_list(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用！", ephemeral=True)
        return
    
    if not ticket_panels:
        await interaction.response.send_message("📋 没有票务面板。", ephemeral=True)
        return
    
    panels_list = [f"• `{title}`" for title in ticket_panels.keys()]
    embed = discord.Embed(title="📋 票务面板列表", description="\n".join(panels_list), color=discord.Color.blue())
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ticket_show", description="显示所有票务频道（管理员）")
async def ticket_show(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 只有管理员才能使用！", ephemeral=True)
        return
    
    tickets = []
    for cid, info in active_tickets.items():
        channel = interaction.guild.get_channel(int(cid))
        if channel:
            user = interaction.guild.get_member(info.get("user"))
            user_name = user.name if user else "未知"
            tickets.append(f"- {channel.mention} (创建者: {user_name})")
    
    if tickets:
        embed = discord.Embed(title="📋 当前票务列表", description="\n".join(tickets), color=discord.Color.blue())
        await interaction.response.send_message(embed=embed)
    else:
        await interaction.response.send_message("📋 当前没有票务。")

# ========== 数学游戏 ==========
@bot.tree.command(name="maths_game", description="开始数学游戏（管理员）")
async def maths_game(interaction: discord.Interaction, 频道: discord.TextChannel):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 没有权限！", ephemeral=True)
        return
    
    if 频道.id in math_game_active:
        await interaction.response.send_message("❌ 已有游戏在进行！", ephemeral=True)
        return
    
    math_game_active[频道.id] = {"current": 1, "last_user": None, "active": True}
    await 频道.send("🧮 **数学接龙游戏开始！**\n回复下一个数字，不能连续回复两次。\n**当前数字：1**")
    await interaction.response.send_message(f"✅ 游戏已在 {频道.mention} 开始！", ephemeral=True)

@bot.tree.command(name="maths_stop", description="停止数学游戏（管理员）")
async def maths_stop(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 没有权限！", ephemeral=True)
        return
    
    if interaction.channel.id in math_game_active:
        del math_game_active[interaction.channel.id]
        await interaction.response.send_message("🛑 游戏已停止！")
    else:
        await interaction.response.send_message("❌ 没有进行中的游戏！", ephemeral=True)

# ========== 其他命令 ==========
@bot.tree.command(name="你好", description="打招呼")
async def hello(interaction: discord.Interaction):
    await interaction.response.send_message(f"你好呀 {interaction.user.name}！")

@bot.tree.command(name="ping", description="查看延迟")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"🏓 延迟 {round(bot.latency * 1000)}ms")

@bot.tree.command(name="text", description="匿名说话（管理员）")
async def text(interaction: discord.Interaction, 内容: str, 频道: discord.TextChannel = None):
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("❌ 没有权限！", ephemeral=True)
        return
    channel = 频道 or interaction.channel
    await channel.send(内容)
    await interaction.response.send_message(f"✅ 已发送到 {channel.mention}", ephemeral=True)

@bot.tree.command(name="help", description="查看所有命令")
async def help_menu(interaction: discord.Interaction):
    help_text = """
🤖 **命令列表**

**基础：** `/help` `/ping` `/你好`

**关键词：** `/toggle_keyword`

**匿名说话：** `/text`

**欢迎/告别：**
`/welcome [频道]` - 开关/设置频道
`/farewell [频道]` - 开关/设置频道
`/welcome_msg [消息] [频道]` - 设置欢迎消息
`/farewell_msg [消息] [频道]` - 设置告别消息
`/welcome_status` - 查看状态

**票务：**
`/ticket_create` - 创建面板
`/ticket_delete` - 删除面板
`/ticket_panels` - 显示面板
`/ticket_show` - 显示票务

**数学游戏：**
`/maths_game` `/maths_stop`
"""
    await interaction.response.send_message(help_text)

# ========== 消息监听 ==========
@bot.event
async def on_message(message):
    if message.author.bot:
        return
    
    # 数学游戏
    if message.channel.id in math_game_active:
        game = math_game_active[message.channel.id]
        if message.content.isdigit():
            num = int(message.content)
            if num == game["current"]:
                if game["last_user"] == message.author.id:
                    await message.add_reaction("❌")
                    await message.delete()
                else:
                    await message.add_reaction("✅")
                    game["current"] += 1
                    game["last_user"] = message.author.id
            else:
                await message.add_reaction("❌")
                await message.delete()
    
    # 关键词检测
    if message.guild:
        guild_id = message.guild.id
        if get_guild_setting(guild_id, "keyword_on", False):
            msg = message.content.lower()
            if any(word in msg for word in ["你好", "嗨"]):
                await message.channel.send(f"你好啊 {message.author.name}！👋")
            elif any(word in msg for word in ["谢谢", "感谢"]):
                await message.channel.send("不客气！😊")
            elif "晚安" in msg:
                await message.channel.send("晚安啦，做个好梦~ 🌙")
            elif any(word in msg for word in ["hi", "hello"]):
                await message.channel.send(f"hi {message.author.name}!👋")
    
    await bot.process_commands(message)

# ========== 运行 ==========
bot.run(os.environ["DISCORD_TOKEN"])