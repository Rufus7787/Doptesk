"""Maak embeddings voor alle meldingen (voor "vergelijkbare meldingen").

Zorg eerst dat het embedding-model draait (zie ai.py), daarna:

    .venv\\Scripts\\python.exe app\\indexeer.py

Alleen nieuwe of gewijzigde meldingen worden opnieuw berekend, dus je kunt dit
zo vaak draaien als je wilt. Met --opnieuw begin je helemaal opnieuw.
"""
import argparse
import sys
import time

import ai
import db


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--opnieuw", action="store_true", help="alle embeddings weggooien en opnieuw maken")
    args = parser.parse_args()

    conn = db.verbind()
    ai.maak_schema(conn)
    if args.opnieuw:
        conn.execute("DELETE FROM embeddings")
        conn.commit()

    print(f"Embedding-model: {ai.EMBED_URL}")
    if not ai.is_bereikbaar():
        print("Het embedding-model is niet bereikbaar. Start eerst llama-server met --embedding (zie app/ai.py).")
        sys.exit(1)

    start = time.time()

    def voortgang(klaar, totaal):
        print(f"\r  {klaar}/{totaal} meldingen", end="", flush=True)

    n = ai.indexeer(conn, voortgang=voortgang)
    if n:
        print()
    print(f"Klaar: {n} meldingen bijgewerkt in {time.time() - start:.1f} s, "
          f"{ai.aantal_geindexeerd(conn)} in totaal geïndexeerd.")


if __name__ == "__main__":
    main()
