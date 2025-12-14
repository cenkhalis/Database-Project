# update_category_descriptions.py

from db import get_connection

descriptions = {
    "Multi-player": "Games that allow multiple players to participate together or against each other.",
    "Online Multi-Player": "Games that support multiplayer gameplay over the internet with other players.",
    "Local Multi-Player": "Games that allow multiple players to play on the same device or local network.",
    "Valve Anti-Cheat enabled": "Games protected by Valve Anti-Cheat (VAC) system to prevent cheating.",
    "Single-player": "Games designed to be played by a single player without multiplayer interaction.",
    "Steam Cloud": "Games that use Steam Cloud to store save data and settings online.",
    "Steam Achievements": "Games that include achievements which players can unlock during gameplay.",
    "Steam Trading Cards": "Games that drop Steam Trading Cards which can be collected and traded.",
    "Captions available": "Games that provide captions for audio content to improve accessibility.",
    "Partial Controller Support": "Games that support game controllers with limited functionality.",
    "Includes Source SDK": "Games that include the Source Software Development Kit for modding.",
    "Cross-Platform Multiplayer": "Games that allow players on different platforms to play together.",
    "Stats": "Games that track player statistics such as scores or progress.",
    "Commentary available": "Games that include developer commentary for insights into development.",
    "Includes level editor": "Games that include tools allowing players to create or edit levels.",
    "Steam Workshop": "Games that support Steam Workshop for user-generated content.",
    "In-App Purchases": "Games that offer additional content or items for purchase inside the game.",
    "Co-op": "Games that allow players to cooperate to achieve common objectives.",
    "Full controller support": "Games that fully support game controllers for gameplay.",
    "Steam Leaderboards": "Games that include online leaderboards to compare player rankings.",
    "SteamVR Collectibles": "Games that offer collectibles usable in SteamVR environments.",
    "Online Co-op": "Games that support cooperative gameplay over the internet.",
    "Shared/Split Screen": "Games that allow multiple players to share the same screen.",
    "Local Co-op": "Games that allow cooperative gameplay on the same device.",
    "MMO": "Massively Multiplayer Online games with large numbers of players.",
    "VR Support": "Games that support Virtual Reality hardware and gameplay.",
    "Mods": "Games that support community-created modifications.",
    "Mods (require HL2)": "Mods that require Half-Life 2 to function properly.",
    "Steam Turn Notifications": "Games that send notifications when it is a player's turn."
}

def main():
    conn = get_connection()
    cur = conn.cursor()

    update_sql = """
        UPDATE categories
        SET description = %s
        WHERE category_name = %s
    """

    updated = 0
    for category_name, desc in descriptions.items():
        cur.execute(update_sql, (desc, category_name))
        updated += cur.rowcount

    conn.commit()

    cur.close()
    conn.close()

    print(f"✅ {updated} category descriptions updated successfully.")

if __name__ == "__main__":
    main()
