import os
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from openai import OpenAI

TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
client = OpenAI(api_key="YOUR_OPENAI_API_KEY")

STYLE_LIBRARY = {
    "anime": "anime style, detailed, cinematic lighting",
    "hero": "hero action manga style, dynamic poses, intense shading",
    "dark": "dark manga style, heavy shadows, dramatic mood",
    "cyber": "cyberpunk manga style, neon lights, futuristic city",
}

user_memory = {}  # stores characters per user


# ---------------- STORY BREAKDOWN ----------------
def build_chapter_plan(story):
    res = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": "Break the story into 4-6 manga pages. Each page should describe what happens clearly."
            },
            {"role": "user", "content": story}
        ]
    )
    return res.choices[0].message.content


# ---------------- CHARACTER MEMORY ----------------
def get_or_create_character(user_id, story):
    if user_id in user_memory:
        return user_memory[user_id]

    res = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": "Extract ONE main character description (appearance, clothing, vibe). Be consistent and detailed."
            },
            {"role": "user", "content": story}
        ]
    )

    character = res.choices[0].message.content
    user_memory[user_id] = character
    return character


# ---------------- PAGE PROMPT ----------------
def build_page_prompt(page_text, character, style):
    return f"""
Create a single manga page with multiple panels.

MAIN CHARACTER (must stay consistent):
{character}

PAGE CONTENT:
{page_text}

STYLE:
{style}

Rules:
- 4 to 8 panels
- manga page layout with borders
- cinematic storytelling
- expressive faces
- dynamic action composition
- consistent character design
"""


# ---------------- CHAPTER COMMAND ----------------
async def chapter(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    story = " ".join(context.args)

    if not story:
        await update.message.reply_text("Use: /chapter your story here")
        return

    await update.message.reply_text("Building your manga chapter... 📖🔥")

    style = STYLE_LIBRARY["hero"]

    character = get_or_create_character(user_id, story)
    chapter_plan = build_chapter_plan(story)

    pages = chapter_plan.split("Page")

    for i, page in enumerate(pages[1:], start=1):
        prompt = build_page_prompt(page, character, style)

        result = client.images.generate(
            model="gpt-image-1",
            prompt=prompt,
            size="1024x1024"
        )

        image_url = result.data[0].url
        await update.message.reply_photo(photo=image_url, caption=f"Page {i}")


# ---------------- STYLE COMMAND ----------------
async def style(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chosen = context.args[0] if context.args else "anime"

    STYLE_LIBRARY["current"] = STYLE_LIBRARY.get(chosen, STYLE_LIBRARY["anime"])
    await update.message.reply_text(f"Style set to: {chosen}")


# ---------------- BOT START ----------------
def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("chapter", chapter))
    app.add_handler(CommandHandler("style", style))

    app.run_polling()


if __name__ == "__main__":
    main()
