
import discord
import os

intents = discord.Intents.default()

class Poro(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()

    async def on_ready(self):
        print(f"Poro está online como {self.user}")

bot = Poro()

@bot.tree.command(
    name="verificar-elo",
    description="Envie uma captura de tela para solicitar a verificação do seu elo."
)
async def verificar_elo(
    interaction: discord.Interaction,
    imagem: discord.Attachment
):
    if not imagem.content_type or not imagem.content_type.startswith("image/"):
        await interaction.response.send_message(
            "Por favor, envie uma imagem válida! 🐾",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        "Sua captura de tela foi recebida! 🐾\n"
        "Em breve ela será encaminhada para análise da staff.",
        ephemeral=True
    )

bot.run(os.environ["DISCORD_TOKEN"])
