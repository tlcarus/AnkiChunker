# -*- coding: utf-8 -*-
# Anki Add-on: Dynamic New Cards Count Based on Marked Card Distance
# Suspends/unsuspends cards to control how many new cards are available

import time
from aqt import mw
from anki.hooks import addHook
from aqt.utils import showInfo

TRIGGER_STRING = "~"

def today():
    return int(time.strftime("%Y%m%d"))

def manage_card_suspension(deck_id):
    """Suspend/unsuspend cards to control new card availability"""
    col = mw.col
    if not col:
        print("DEBUG: No collection in manage_card_suspension")
        return

    deck = col.decks.get(deck_id)
    deck_name = deck["name"]
    print(f"DEBUG: manage_card_suspension called for deck '{deck_name}'")
    
    if TRIGGER_STRING not in deck_name:
        print(f"DEBUG: Deck '{deck_name}' doesn't contain trigger '{TRIGGER_STRING}'")
        return

    # Check if already processed today
    last = deck.get("lastChunkUpdate", 0)
    today_val = today()
    print(f"DEBUG: Last update: {last}, Today: {today_val}")
    if last == today_val:
        print("DEBUG: Already processed today, skipping")
        return

    # Get all new cards (including suspended ones) ordered by due
    new_cards = col.db.all("""
        SELECT id, due, queue FROM cards
        WHERE did = ? AND (queue = 0 OR queue = -1)
        ORDER BY due
    """, deck_id)

    print(f"DEBUG: Found {len(new_cards)} new cards")
    if not new_cards:
        print("DEBUG: No new cards found")
        return

    print(f"DEBUG: New card dues/queues: {[(card[1], card[2]) for card in new_cards[:5]]}")  # Show first 5
    top_new_due = new_cards[0][1]
    print(f"DEBUG: Top new card due: {top_new_due}")

    # Find ALL marked cards (including suspended ones) to debug
    all_marked = col.db.all("""
        SELECT c.due, c.queue FROM cards c
        JOIN notes n ON c.nid = n.id
        WHERE c.did = ? AND n.tags LIKE '%marked%'
        AND (c.queue = 0 OR c.queue = -1)
        ORDER BY c.due
    """, deck_id)
    print(f"DEBUG: Found {len(all_marked)} marked cards with dues/queues: {[(m[0], m[1]) for m in all_marked]}")

    # Find next marked card after the top new card
    marked_card = col.db.first("""
        SELECT c.due FROM cards c
        JOIN notes n ON c.nid = n.id
        WHERE c.did = ? AND n.tags LIKE '%marked%'
        AND (c.queue = 0 OR c.queue = -1)
        AND c.due > ?
        ORDER BY c.due
        LIMIT 1
    """, deck_id, top_new_due)

    if not marked_card:
        print("DEBUG: No marked card found after top new card")
        # No marked card found - unsuspend all new cards
        cards_to_unsuspend = [card[0] for card in new_cards]
        if cards_to_unsuspend:
            col.sched.unsuspend_cards(cards_to_unsuspend)
        target_count = len(new_cards)
    else:
        marked_due = marked_card[0]
        target_count = marked_due - top_new_due
        print(f"DEBUG: Next marked card due: {marked_due}, target count: {target_count}")

        # Get cards to keep active (within target range)
        cards_to_keep = []
        cards_to_suspend = []
        
        for card_id, card_due, card_queue in new_cards:
            if card_due < top_new_due + target_count:
                cards_to_keep.append(card_id)
            else:
                cards_to_suspend.append(card_id)

        print(f"DEBUG: Cards to keep: {len(cards_to_keep)}, Cards to suspend: {len(cards_to_suspend)}")

        # Unsuspend cards we want to keep active
        if cards_to_keep:
            col.sched.unsuspend_cards(cards_to_keep)
        
        # Suspend cards beyond our target
        if cards_to_suspend:
            col.sched.suspend_cards(cards_to_suspend)

    # Mark as updated today
    deck["lastChunkUpdate"] = today_val
    col.decks.save(deck)

    print(f"DEBUG: Completed processing for deck '{deck_name}' with target {target_count}")
    # showInfo(f"[{deck_name}] Adjusted to show {target_count} new cards")

def on_deck_browser_refresh():
    """Process all tilde-decks when deck browser refreshes"""
    print("DEBUG: Deck browser refresh hook called")
    try:
        if not mw.col:
            print("DEBUG: No collection available")
            return
        
        decks = mw.col.decks.all_names_and_ids()
        print(f"DEBUG: Found {len(decks)} decks")
        
        for deck_info in decks:
            deck_name = deck_info.name
            deck_id = deck_info.id
            print(f"DEBUG: Processing deck '{deck_name}' (ID: {deck_id})")
            if TRIGGER_STRING in deck_name:
                print(f"DEBUG: Deck '{deck_name}' has trigger string")
                manage_card_suspension(deck_id)
            else:
                print(f"DEBUG: Deck '{deck_name}' does not have trigger string")
    except Exception as e:
        print(f"Marked chunker error: {e}")
        import traceback
        traceback.print_exc()

# Try multiple hooks to ensure we catch deck browser activity
addHook("deckBrowser.refresh", on_deck_browser_refresh)
addHook("deckBrowser.will_show", on_deck_browser_refresh)
addHook("profileLoaded", on_deck_browser_refresh)