import sqlite3
import pandas as pd
import argparse
import json
import uuid

# Reuse from Step 6 — includes enhanced ability/move logic
from step6_challenger_engine import (
    TYPE_CHART, get_multiplier, load_gym_leader_team,
    ABILITY_IMMUNITIES, parse_abilities, bulk_score, offense_score,
)
from step8_audit_log import log_action


def calculate_team_weaknesses(team_a, team_b):
    """
    Counts how many Pokémon in team_a are weak to at least one Pokémon in team_b.
    Now ability-aware: Levitate, Flash Fire, etc. negate relevant weaknesses.
    """
    weaknesses = 0
    for a_poke in team_a:
        a_types      = [t.lower() for t in [a_poke.get('type_1'), a_poke.get('type_2')]
                        if t and not pd.isna(t)]
        a_abilities  = parse_abilities(a_poke.get('abilities', ''))

        for b_poke in team_b:
            b_types = [t.lower() for t in [b_poke.get('type_1'), b_poke.get('type_2')]
                       if t and not pd.isna(t)]
            # Ability-aware multiplier check
            max_mult = max(
                [get_multiplier(bt, a_types, a_abilities) for bt in b_types],
                default=1.0
            ) if b_types and a_types else 1.0

            if max_mult > 1:
                weaknesses += 1
                break  # count once per a_poke
    return weaknesses


def team_avg_offense(team):
    """Average peak offensive stat across team."""
    if not team:
        return 0.0
    return sum(offense_score(p) for p in team) / len(team)


def team_avg_bulk(team):
    """Average bulk score (HP × (Def+SpDef)/100) across team."""
    if not team:
        return 0.0
    return sum(bulk_score(p) for p in team) / len(team)


def predict_battle(match_id, gym_leader, challenger, gl_team_names, chall_team_names):
    conn = sqlite3.connect('pokeday2.db')

    gl_team    = load_gym_leader_team(conn, gl_team_names)    if gl_team_names    else []
    chall_team = load_gym_leader_team(conn, chall_team_names) if chall_team_names else []

    if not gl_team or not chall_team:
        print("Error: Could not load one or both teams.")
        conn.close()
        return

    # ── Enhanced scoring ──────────────────────────────────────────────────────
    gl_weaknesses    = calculate_team_weaknesses(gl_team,    chall_team)
    chall_weaknesses = calculate_team_weaknesses(chall_team, gl_team)

    # Offense differential (peak stat, not avg BST)
    off_diff  = team_avg_offense(chall_team) - team_avg_offense(gl_team)

    # Bulk differential (survivability)
    bulk_diff = team_avg_bulk(chall_team) - team_avg_bulk(gl_team)

    # Weakness differential (each net weakness = ~10pt swing)
    weakness_diff = gl_weaknesses - chall_weaknesses

    # Combined score: positive = challenger advantage
    score = (off_diff * 0.15) + (bulk_diff * 0.05) + (weakness_diff * 10)

    # ── Determine winner ──────────────────────────────────────────────────────
    if score > 0:
        predicted_winner = challenger
        confidence = min(50 + score, 99.9)
        reason = (
            f"Challenger has higher offense (+{off_diff:.1f}), "
            f"bulk diff {bulk_diff:+.1f}, "
            f"fewer type weaknesses (GL: {gl_weaknesses}, Chall: {chall_weaknesses})"
        )
    elif score < 0:
        predicted_winner = gym_leader
        confidence = min(50 + abs(score), 99.9)
        reason = (
            f"Gym Leader has higher offense (+{-off_diff:.1f}), "
            f"bulk diff {-bulk_diff:+.1f}, "
            f"fewer type weaknesses (GL: {gl_weaknesses}, Chall: {chall_weaknesses})"
        )
    else:
        predicted_winner = "Tie"
        confidence = 50.0
        reason = "Teams are evenly matched across offense, bulk, and type coverage."

    print(f"\n--- Battle Prediction [{match_id}] ---")
    print(f"Gym Leader:      {gym_leader}")
    print(f"Challenger:      {challenger}")
    print(f"Predicted Winner: {predicted_winner}")
    print(f"Confidence:       {confidence:.2f}%")
    print(f"Reason:           {reason}")

    # Save prediction before battle
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO prediction
        (match_id, gym_leader, challenger, gym_leader_team, challenger_team,
         predicted_winner, confidence_score, prediction_reason)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        match_id, gym_leader, challenger,
        json.dumps(gl_team), json.dumps(chall_team),
        predicted_winner, confidence, reason,
    ))
    conn.commit()
    print("Prediction saved to database!")
    conn.close()

    log_action("Engine", "Made Prediction", "prediction",
               None, {"match_id": match_id, "predicted_winner": predicted_winner})

    return predicted_winner, confidence, reason


def record_ground_truth(match_id, actual_winner, final_score="2-0",
                         number_of_turns=15, replay_link="http://replay",
                         photo_link="http://photo"):
    conn = sqlite3.connect('pokeday2.db')
    cursor = conn.cursor()

    cursor.execute("SELECT predicted_winner FROM prediction WHERE match_id = ?", (match_id,))
    row = cursor.fetchone()
    if not row:
        print(f"Error: Match ID {match_id} not found in predictions.")
        conn.close()
        return

    predicted_winner   = row[0]
    correct_prediction = (predicted_winner.lower() == actual_winner.lower())

    cursor.execute('''
        INSERT INTO ground_truth
        (match_id, actual_winner, correct_prediction, final_score,
         number_of_turns, replay_link, screenshot_or_photo_link)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (
        match_id, actual_winner, correct_prediction,
        final_score, number_of_turns, replay_link, photo_link,
    ))
    conn.commit()
    print(f"\n--- Ground Truth Recorded [{match_id}] ---")
    print(f"Actual Winner:  {actual_winner}")
    print(f"Prediction was: {'CORRECT' if correct_prediction else 'INCORRECT'} (Predicted {predicted_winner})")
    conn.close()

    log_action("Operator", "Recorded Result", "ground_truth",
               None, {"match_id": match_id, "actual_winner": actual_winner})

    return correct_prediction


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Battle Prediction Engine")
    parser.add_argument("--mode",       type=str, choices=['predict', 'record'], required=True)
    parser.add_argument("--match_id",   type=str, required=True)
    parser.add_argument("--gl",         type=str)
    parser.add_argument("--challenger", type=str)
    parser.add_argument("--gl_team",    type=str, nargs='*')
    parser.add_argument("--chall_team", type=str, nargs='*')
    parser.add_argument("--winner",     type=str)
    args = parser.parse_args()

    if args.mode == 'predict':
        predict_battle(args.match_id, args.gl, args.challenger,
                       args.gl_team, args.chall_team)
    elif args.mode == 'record':
        record_ground_truth(args.match_id, args.winner)
