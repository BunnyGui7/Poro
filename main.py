
import traceback
import os
import discord

CHANNEL_ID = 1580625633283940562
STAFF_ROLE_NAME = "Adm"

ELO_ROLES = [
    "Ferro", "Bronze", "Prata", "Ouro", "Platina",
    "Esmeralda", "Diamante", "Mestre", "Grão-Mestre",
    "Desafiante", "Monarca"
]

intents = discord.Intents.default()


def is_staff(member):
    if not isinstance(member, discord.Member):
        return False

    return (
        member.guild_permissions.administrator
        or any(
            role.name.casefold() == STAFF_ROLE_NAME.casefold()
            for role in member.roles
        )
    )


def get_user_id(message):
    if not message or not message.embeds:
        return None

    footer = message.embeds[0].footer.text or ""

    try:
        return int(footer.split(":", 1)[1].strip())
    except (IndexError, ValueError):
        return None


class EloSelect(discord.ui.Select):
    def __init__(self, selection_view):
        self.selection_view = selection_view

        options = [
            discord.SelectOption(label=elo, value=elo)
            for elo in ELO_ROLES
        ]

        super().__init__(
            placeholder="Escolha o elo do jogador",
            min_values=1,
            max_values=1,
            options=options
        )

    async def callback(self, interaction):
        await self.selection_view.process_selection(
            interaction,
            self.values[0]
        )


class EloSelectView(discord.ui.View):
    def __init__(self, review_message):
        super().__init__(timeout=180)
        self.review_message = review_message
        self.add_item(EloSelect(self))

    async def process_selection(self, interaction, elo):
        await interaction.response.defer(ephemeral=True)

        if not is_staff(interaction.user):
            await interaction.followup.send(
                "Somente a equipe autorizada pode analisar solicitações.",
                ephemeral=True
            )
            return

        guild = interaction.guild

        if guild is None:
            await interaction.followup.send(
                "Não consegui identificar o servidor.",
                ephemeral=True
            )
            return

        embed = self.review_message.embeds[0]

        if embed.title != "Nova solicitação de verificação":
            await interaction.followup.send(
                "Esta solicitação já foi analisada.",
                ephemeral=True
            )
            return

        user_id = get_user_id(self.review_message)

        if user_id is None:
            await interaction.followup.send(
                "Não consegui identificar o jogador.",
                ephemeral=True
            )
            return

        rank_role = discord.utils.get(
            guild.roles,
            name=elo
        )

        if rank_role is None:
            await interaction.followup.send(
                f"Não encontrei o cargo {elo} no servidor.",
                ephemeral=True
            )
            return

        player = guild.get_member(user_id)

        if player is None:
            try:
                player = await guild.fetch_member(user_id)
            except discord.HTTPException:
                await interaction.followup.send(
                    "Não consegui localizar o jogador no servidor.",
                    ephemeral=True
                )
                return

        try:
            await player.add_roles(
                rank_role,
                reason=f"Elo verificado por {interaction.user}"
            )
        except discord.Forbidden:
            await interaction.followup.send(
                "Não consegui atribuir o cargo. "
                "Confira a hierarquia do Poro.",
                ephemeral=True
            )
            return
        except discord.HTTPException:
            await interaction.followup.send(
                "O Discord não permitiu atribuir o cargo.",
                ephemeral=True
            )
            return

        rank_names = {name.casefold() for name in ELO_ROLES}

        old_roles = [
            role for role in player.roles
            if role.id != rank_role.id
            and role.name.casefold() in rank_names
        ]

        cleanup_warning = False

        if old_roles:
            try:
                await player.remove_roles(
                    *old_roles,
                    reason=f"Atualização de elo por {interaction.user}"
                )
            except discord.HTTPException:
                cleanup_warning = True

        embed.title = f"Verificação aprovada — {elo}"
        embed.color = discord.Color.green()

        embed.add_field(
            name="Elo atribuído",
            value=rank_role.mention,
            inline=False
        )

        embed.add_field(
            name="Analisado por",
            value=interaction.user.mention,
            inline=False
        )

        try:
            await self.review_message.edit(
                embed=embed,
                view=None
            )
        except discord.HTTPException:
            pass

        dm_sent = True

        try:
            await player.send(
                f"Sua verificação foi aprovada! 🐾\n"
                f"Seu elo confirmado é **{elo}**."
            )
        except discord.HTTPException:
            dm_sent = False

        result = f"Cargo **{elo}** atribuído a {player.mention}!"

        if cleanup_warning:
            result += "\nNão consegui remover um cargo de elo anterior."

        if not dm_sent:
            result += "\nNão consegui enviar a DM ao jogador."

        await interaction.followup.send(
            result,
            ephemeral=True
        )


class ReviewView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def on_error(self, interaction, error, item):
        print("========== ERRO NOS BOTOES DO PORO ==========")
        print(f"Botão: {item}")

        traceback.print_exception(
            type(error),
            error,
            error.__traceback__
        )

        try:
            if interaction.response.is_done():
                await interaction.followup.send(
                    "Ocorreu um erro ao processar este botão. Avise a staff.",
                    ephemeral=True
                )
            else:
                await interaction.response.send_message(
                    "Ocorreu um erro ao processar este botão. Avise a staff.",
                    ephemeral=True
                )
        except discord.HTTPException:
            pass

    @discord.ui.button(
        label="Aprovar",
        style=discord.ButtonStyle.success,
        custom_id="poro:aprovar"
    )
    async def approve(self, interaction, button):
        await interaction.response.defer(ephemeral=True)

        if not is_staff(interaction.user):
            await interaction.followup.send(
                "Somente a equipe autorizada pode analisar solicitações.",
                ephemeral=True
            )
            return

        message = interaction.message

        if not message or not message.embeds:
            await interaction.followup.send(
                "Solicitação não encontrada.",
                ephemeral=True
            )
            return

        if message.embeds[0].title != "Nova solicitação de verificação":
            await interaction.followup.send(
                "Esta solicitação já foi analisada.",
                ephemeral=True
            )
            return

        await interaction.followup.send(
            "Escolha o elo que será atribuído ao jogador:",
            view=EloSelectView(message),
            ephemeral=True
        )

    @discord.ui.button(
        label="Rejeitar",
        style=discord.ButtonStyle.danger,
        custom_id="poro:rejeitar"
    )
    async def reject(self, interaction, button):
        await interaction.response.defer(ephemeral=True)

        if not is_staff(interaction.user):
            await interaction.followup.send(
                "Somente a equipe autorizada pode analisar solicitações.",
                ephemeral=True
            )
            return

        message = interaction.message
        user_id = get_user_id(message)

        if user_id is None or not message.embeds:
            await interaction.followup.send(
                "Não consegui identificar esta solicitação.",
                ephemeral=True
            )
            return

        embed = message.embeds[0]

        if embed.title != "Nova solicitação de verificação":
            await interaction.followup.send(
                "Esta solicitação já foi analisada.",
                ephemeral=True
            )
            return

        embed.title = "Verificação rejeitada"
        embed.color = discord.Color.red()

        embed.add_field(
            name="Analisado por",
            value=interaction.user.mention,
            inline=False
        )

        try:
            await message.edit(
                embed=embed,
                view=None
            )
        except discord.HTTPException:
            await interaction.followup.send(
                "Não consegui atualizar a solicitação.",
                ephemeral=True
            )
            return

        try:
            user = await interaction.client.fetch_user(user_id)
            await user.send(
                "Sua solicitação de verificação foi rejeitada. "
                "Entre em contato com a staff para mais informações."
            )
            result = "Solicitação rejeitada e jogador notificado."
        except discord.HTTPException:
            result = (
                "Solicitação rejeitada, mas não consegui enviar a DM."
            )

        await interaction.followup.send(
            result,
            ephemeral=True
        )


class Poro(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)

    async def setup_hook(self):
        self.add_view(ReviewView())
        await self.tree.sync()

    async def on_ready(self):
        print(f"Poro está online como {self.user}")


bot = Poro()


@bot.tree.command(
    name="verificar-elo",
    description="Envie uma captura de tela para verificar seu elo."
)
async def verificar_elo(
    interaction: discord.Interaction,
    imagem: discord.Attachment
):
    if interaction.guild is None:
        await interaction.response.send_message(
            "Use este comando dentro do servidor.",
            ephemeral=True
        )
        return

    content_type = imagem.content_type or ""
    filename = imagem.filename.lower()

    is_image = (
        content_type.startswith("image/")
        or filename.endswith(
            (".png", ".jpg", ".jpeg", ".webp", ".gif")
        )
    )

    if not is_image:
        await interaction.response.send_message(
            "Por favor, envie uma imagem válida! 🐾",
            ephemeral=True
        )
        return

    await interaction.response.defer(
        ephemeral=False,
        thinking=True
    )

    try:
        canal = await bot.fetch_channel(CHANNEL_ID)

        if not isinstance(
            canal,
            (discord.TextChannel, discord.Thread)
        ):
            raise ValueError("O canal configurado não é de texto.")

        if canal.guild.id != interaction.guild.id:
            raise ValueError("O canal pertence a outro servidor.")

        embed = discord.Embed(
            title="Nova solicitação de verificação",
            description=(
                f"**Jogador:** {interaction.user.mention}\n"
                f"**Nome:** {interaction.user.display_name}"
            ),
            color=discord.Color.blue()
        )

        embed.set_image(
            url=f"attachment://{imagem.filename}"
        )

        embed.set_footer(
            text=f"Solicitante: {interaction.user.id}"
        )

        arquivo = await imagem.to_file()

        await canal.send(
            embed=embed,
            file=arquivo,
            view=ReviewView()
        )

        await interaction.edit_original_response(
            content=(
                "📨 Sua solicitação foi recebida e encaminhada "
                "para a equipe! Aguarde a análise dos administradores. 🐾"
            )
        )

    except Exception as erro:
        print(f"Erro ao enviar solicitação: {erro}")
        traceback.print_exc()

        await interaction.edit_original_response(
            content="Não consegui enviar sua imagem. Avise a staff!"
        )


bot.run(os.environ["DISCORD_TOKEN"])
