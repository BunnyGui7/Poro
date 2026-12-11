
import discord
import os

CHANNEL_ID = 1580625633283940562

intents = discord.Intents.default()


class ReviewView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def check_staff(self, interaction):
        if interaction.guild is None or interaction.channel is None:
            await interaction.response.send_message(
                "Esta ação só pode ser realizada no servidor.",
                ephemeral=True
            )
            return False

        permissions = interaction.channel.permissions_for(
            interaction.user
        )

        if not permissions.view_channel:
            await interaction.response.send_message(
                "Você não tem autorização para analisar este pedido.",
                ephemeral=True
            )
            return False

        return True

    async def finish_review(self, interaction, approved):
        if not await self.check_staff(interaction):
            return

        message = interaction.message

        if not message or not message.embeds:
            await interaction.response.send_message(
                "Não foi possível localizar a solicitação.",
                ephemeral=True
            )
            return

        embed = message.embeds[0]

        if embed.title != "Nova solicitação de verificação":
            await interaction.response.send_message(
                "Esta solicitação já foi analisada ou está inválida.",
                ephemeral=True
            )
            return

        footer = embed.footer.text or ""

        try:
            user_id = int(
                footer.replace("Solicitante: ", "", 1)
            )
        except ValueError:
            await interaction.response.send_message(
                "Não consegui identificar o jogador.",
                ephemeral=True
            )
            return

        if approved:
            embed.title = "Verificação aprovada"
            embed.color = discord.Color.green()
            result = (
                "Sua solicitação de verificação foi aprovada! 🐾"
            )
        else:
            embed.title = "Verificação rejeitada"
            embed.color = discord.Color.red()
            result = (
                "Sua solicitação de verificação foi rejeitada. "
                "Entre em contato com a staff para mais informações."
            )

        embed.add_field(
            name="Analisado por",
            value=interaction.user.mention,
            inline=False
        )

        await interaction.response.edit_message(
            embed=embed,
            view=None
        )

        try:
            user = await interaction.client.fetch_user(user_id)
            await user.send(result)

            await interaction.followup.send(
                "Decisão registrada e jogador notificado! 🐾",
                ephemeral=True
            )

        except discord.HTTPException:
            await interaction.followup.send(
                "Decisão registrada, mas não consegui enviar "
                "uma mensagem privada ao jogador.",
                ephemeral=True
            )

    @discord.ui.button(
        label="Aprovar",
        style=discord.ButtonStyle.success,
        custom_id="poro:aprovar"
    )
    async def approve(self, interaction, button):
        await self.finish_review(interaction, True)

    @discord.ui.button(
        label="Rejeitar",
        style=discord.ButtonStyle.danger,
        custom_id="poro:rejeitar"
    )
    async def reject(self, interaction, button):
        await self.finish_review(interaction, False)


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
    if (
        not imagem.content_type
        or not imagem.content_type.startswith("image/")
    ):
        await interaction.response.send_message(
            "Por favor, envie uma imagem válida! 🐾",
            ephemeral=True
        )
        return

    await interaction.response.defer(
        ephemeral=True,
        thinking=True
    )

    try:
        canal = await bot.fetch_channel(CHANNEL_ID)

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

        await interaction.followup.send(
            "Sua imagem foi enviada para análise da staff! 🐾",
            ephemeral=True
        )

    except Exception as erro:
        print(f"Erro ao enviar solicitação: {erro}")

        await interaction.followup.send(
            "Não consegui enviar sua imagem. Avise a staff!",
            ephemeral=True
        )


bot.run(os.environ["DISCORD_TOKEN"])
