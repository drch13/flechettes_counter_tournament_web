"""Application web de suivi de tournois de fléchettes.

Lancer avec :  python app.py
Puis ouvrir http://127.0.0.1:5000 dans le navigateur.
"""
from datetime import datetime, timezone

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, url_for

import db
import logique

app = Flask(__name__)
app.secret_key = "dev-local-flechettes"  # usage local uniquement


def maintenant():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- utilitaires

def tournoi_actif(conn):
    return conn.execute(
        "SELECT * FROM tournoi WHERE statut = 'actif' ORDER BY id DESC LIMIT 1"
    ).fetchone()


def joueurs_du_tournoi(conn, tournoi_id):
    return conn.execute(
        "SELECT j.* FROM joueur j JOIN tournoi_joueur tj ON tj.joueur_id = j.id "
        "WHERE tj.tournoi_id = ? ORDER BY j.nom",
        (tournoi_id,),
    ).fetchall()


def scores_match(conn, match_id):
    """Score total (points de fléchettes retenus) par joueur pour un match."""
    rows = conn.execute(
        "SELECT joueur_id, SUM(score) AS s FROM manche WHERE match_id = ? GROUP BY joueur_id",
        (match_id,),
    ).fetchall()
    return {r["joueur_id"]: r["s"] or 0 for r in rows}


def generer_matchs(conn, tournoi_id, joueur_ids):
    """Round-robin : chaque paire de joueurs joue exactement une fois."""
    for i in range(len(joueur_ids)):
        for k in range(i + 1, len(joueur_ids)):
            conn.execute(
                "INSERT INTO match (tournoi_id, joueur1_id, joueur2_id) VALUES (?, ?, ?)",
                (tournoi_id, joueur_ids[i], joueur_ids[k]),
            )


def etat_match(conn, m):
    """Recalcule l'état courant d'un match à partir des manches enregistrées."""
    t = conn.execute("SELECT * FROM tournoi WHERE id = ?", (m["tournoi_id"],)).fetchone()
    mode, sous_mode, target = t["mode"], t["sous_mode"], t["target"]
    manches = conn.execute(
        "SELECT * FROM manche WHERE match_id = ? ORDER BY numero, joueur_id", (m["id"],)
    ).fetchall()
    joueurs = {}
    for jid in (m["joueur1_id"], m["joueur2_id"]):
        total = 0
        reste = None if mode == "toujours_plus" else target
        max_rate = 0
        victoire = False
        manche_victoire = None
        for mn in manches:
            if mn["joueur_id"] != jid:
                continue
            total += mn["score"]
            if mode != "toujours_plus" and not mn["bust"]:
                reste -= mn["score"]
            if mode == "toujours_plus" and sous_mode == "sadique":
                for l in conn.execute(
                    "SELECT zone, points_bruts FROM lancer WHERE manche_id = ? ORDER BY numero",
                    (mn["id"],),
                ):
                    if l["zone"].upper() in logique._RATE:
                        max_rate = 0
                    else:
                        max_rate = max(max_rate, l["points_bruts"])
            if mode != "toujours_plus" and reste == 0:
                victoire = True
                manche_victoire = mn["numero"]
        joueurs[jid] = {
            "total": total,
            "reste": reste,
            "victoire": victoire,
            "manche_victoire": manche_victoire,
            "max_rate": max_rate,
        }
    prochaine = 1 + max((mn["numero"] for mn in manches), default=0)
    return {
        "mode": mode,
        "sous_mode": sous_mode,
        "target": target,
        "joueurs": joueurs,
        "prochaine_manche": prochaine,
    }


def calculer_classement(conn, tournoi_id):
    """Classement d'un tournoi : matchs joués, points de match (3/1/0),
    somme des points de fléchettes, goal average (somme des écarts)."""
    stats = {
        j["id"]: {"nom": j["nom"], "joues": 0, "pts_match": 0, "pts_flechettes": 0, "ga": 0}
        for j in joueurs_du_tournoi(conn, tournoi_id)
    }
    matchs = conn.execute(
        "SELECT * FROM match WHERE tournoi_id = ? AND statut = 'termine'", (tournoi_id,)
    ).fetchall()
    for m in matchs:
        s = scores_match(conn, m["id"])
        t1 = s.get(m["joueur1_id"], 0)
        t2 = s.get(m["joueur2_id"], 0)
        for jid, pts, adv, pm in (
            (m["joueur1_id"], t1, t2, m["points_match_j1"]),
            (m["joueur2_id"], t2, t1, m["points_match_j2"]),
        ):
            st = stats[jid]
            st["joues"] += 1
            st["pts_match"] += pm
            st["pts_flechettes"] += pts
            st["ga"] += pts - adv
    return sorted(
        stats.values(),
        key=lambda s: (-s["pts_match"], -s["pts_flechettes"], -s["ga"], s["nom"]),
    )


def hof_toujours_plus(conn, sous_mode):
    """Top 5 historique des plus gros scores de fléchettes (mode Toujours plus,
    pour un sous-mode donné)."""
    lignes = []
    rows = conn.execute(
        "SELECT m.id, m.date_fin, m.joueur1_id, m.joueur2_id, "
        "j1.nom AS n1, j2.nom AS n2 "
        "FROM match m "
        "JOIN tournoi t ON t.id = m.tournoi_id "
        "JOIN joueur j1 ON j1.id = m.joueur1_id "
        "JOIN joueur j2 ON j2.id = m.joueur2_id "
        "WHERE t.mode = 'toujours_plus' AND t.sous_mode = ? AND m.statut = 'termine'",
        (sous_mode,),
    ).fetchall()
    for r in rows:
        s = scores_match(conn, r["id"])
        total1 = s.get(r["joueur1_id"], 0)
        total2 = s.get(r["joueur2_id"], 0)
        lignes.append({"joueur": r["n1"], "total": total1, "adversaire": r["n2"],
                       "total_adv": total2, "date": r["date_fin"]})
        lignes.append({"joueur": r["n2"], "total": total2, "adversaire": r["n1"],
                       "total_adv": total1, "date": r["date_fin"]})
    lignes.sort(key=lambda l: (-l["total"], l["date"] or ""))
    return lignes[:5]


def hof_cible(conn, target, sous_mode):
    """Top 5 des parties remportées 'tout pile' (501 ou 301, pour un sous-mode
    donné) en un minimum de manches : joueur, manches utilisées (tri croissant),
    adversaire, date."""
    rows = conn.execute(
        "SELECT m.manches_gagnantes, m.date_fin, m.joueur1_id, m.joueur2_id, "
        "m.vainqueur_id, j1.nom AS n1, j2.nom AS n2, v.nom AS nv "
        "FROM match m "
        "JOIN tournoi t ON t.id = m.tournoi_id "
        "JOIN joueur j1 ON j1.id = m.joueur1_id "
        "JOIN joueur j2 ON j2.id = m.joueur2_id "
        "LEFT JOIN joueur v ON v.id = m.vainqueur_id "
        "WHERE t.mode = ? AND t.sous_mode = ? AND m.statut = 'termine' "
        "AND m.manches_gagnantes IS NOT NULL "
        "ORDER BY m.manches_gagnantes ASC, m.date_fin ASC",
        (str(target), sous_mode),
    ).fetchall()
    return [
        {
            "joueur": r["nv"],
            "manches": r["manches_gagnantes"],
            "adversaire": r["n2"] if r["vainqueur_id"] == r["joueur1_id"] else r["n1"],
            "date": r["date_fin"],
        }
        for r in rows[:5]
    ]


# ---------------------------------------------------------------- routes

@app.route("/")
def index():
    conn = db.get_db()
    t = tournoi_actif(conn)
    actif = None
    if t:
        restants = conn.execute(
            "SELECT COUNT(*) AS c FROM match WHERE tournoi_id = ? AND statut = 'a_jouer'",
            (t["id"],),
        ).fetchone()["c"]
        actif = {"tournoi": t, "restants": restants}
    return render_template("index.html", actif=actif)


@app.route("/tournoi")
def voir_tournoi_actif():
    conn = db.get_db()
    t = tournoi_actif(conn)
    if not t:
        flash("Aucun tournoi actif pour le moment : créez-en un !")
        return redirect(url_for("creer_tournoi"))
    return redirect(url_for("voir_tournoi", tournoi_id=t["id"]))


@app.route("/tournoi/creer", methods=["GET", "POST"])
def creer_tournoi():
    if request.method == "POST":
        nom = request.form.get("nom", "").strip()
        mode = request.form.get("mode")
        sous_mode = request.form.get("sous_mode")
        joueurs = [j.strip() for j in request.form.getlist("joueurs") if j.strip()]
        vus = set()
        joueurs = [j for j in joueurs if not (j.lower() in vus or vus.add(j.lower()))]
        erreurs = []
        if not nom:
            erreurs.append("Le nom du tournoi est obligatoire.")
        if mode not in logique.MODES:
            erreurs.append("Mode de jeu invalide.")
        if sous_mode not in logique.SOUS_MODES:
            erreurs.append("Sous-mode invalide.")
        if len(joueurs) < 2:
            erreurs.append("Il faut au moins 2 joueurs.")
        if erreurs:
            for e in erreurs:
                flash(e)
            return redirect(url_for("creer_tournoi"))
        conn = db.get_db()
        with conn:
            conn.execute("UPDATE tournoi SET statut = 'archive' WHERE statut = 'actif'")
            cur = conn.execute(
                "INSERT INTO tournoi (nom, mode, sous_mode, target, date_creation) "
                "VALUES (?, ?, ?, ?, ?)",
                (nom, mode, sous_mode, logique.target_du_mode(mode), maintenant()),
            )
            tournoi_id = cur.lastrowid
            ids = []
            for j in joueurs:
                row = conn.execute("SELECT id FROM joueur WHERE nom = ?", (j,)).fetchone()
                jid = row["id"] if row else conn.execute(
                    "INSERT INTO joueur (nom) VALUES (?)", (j,)
                ).lastrowid
                conn.execute(
                    "INSERT INTO tournoi_joueur (tournoi_id, joueur_id) VALUES (?, ?)",
                    (tournoi_id, jid),
                )
                ids.append(jid)
            generer_matchs(conn, tournoi_id, ids)
        flash(f"Tournoi « {nom} » créé avec {len(ids)} joueurs et "
              f"{len(ids) * (len(ids) - 1) // 2} matchs générés.")
        return redirect(url_for("voir_tournoi", tournoi_id=tournoi_id))
    return render_template("creer_tournoi.html")


@app.route("/tournoi/<int:tournoi_id>")
def voir_tournoi(tournoi_id):
    conn = db.get_db()
    t = conn.execute("SELECT * FROM tournoi WHERE id = ?", (tournoi_id,)).fetchone()
    if not t:
        abort(404)
    rows = conn.execute(
        "SELECT m.*, j1.nom AS nom_j1, j2.nom AS nom_j2, v.nom AS nom_vainqueur "
        "FROM match m "
        "JOIN joueur j1 ON j1.id = m.joueur1_id "
        "JOIN joueur j2 ON j2.id = m.joueur2_id "
        "LEFT JOIN joueur v ON v.id = m.vainqueur_id "
        "WHERE m.tournoi_id = ? ORDER BY m.id",
        (tournoi_id,),
    ).fetchall()
    matchs = []
    for r in rows:
        s = scores_match(conn, r["id"])
        d = dict(r)
        d["score_j1"] = s.get(r["joueur1_id"], 0)
        d["score_j2"] = s.get(r["joueur2_id"], 0)
        matchs.append(d)
    return render_template(
        "tournoi.html",
        tournoi=t,
        matchs=matchs,
        classement=calculer_classement(conn, tournoi_id),
        joueurs=joueurs_du_tournoi(conn, tournoi_id),
        actif=t["statut"] == "actif",
    )


@app.route("/match/<int:match_id>")
def voir_match(match_id):
    conn = db.get_db()
    m = conn.execute(
        "SELECT m.*, j1.nom AS nom_j1, j2.nom AS nom_j2, "
        "t.nom AS tournoi_nom, t.mode AS mode, t.sous_mode AS sous_mode, t.target AS target "
        "FROM match m "
        "JOIN joueur j1 ON j1.id = m.joueur1_id "
        "JOIN joueur j2 ON j2.id = m.joueur2_id "
        "JOIN tournoi t ON t.id = m.tournoi_id "
        "WHERE m.id = ?",
        (match_id,),
    ).fetchone()
    if not m:
        abort(404)
    etat = etat_match(conn, m)
    manches = conn.execute(
        "SELECT mn.*, j.nom AS joueur_nom FROM manche mn "
        "JOIN joueur j ON j.id = mn.joueur_id "
        "WHERE mn.match_id = ? ORDER BY mn.numero, j.nom",
        (match_id,),
    ).fetchall()
    lancers = {
        mn["id"]: conn.execute(
            "SELECT * FROM lancer WHERE manche_id = ? ORDER BY numero", (mn["id"],)
        ).fetchall()
        for mn in manches
    }
    return render_template("match.html", match=m, etat=etat, manches=manches, lancers=lancers)


@app.route("/match/<int:match_id>/manche", methods=["POST"])
def saisir_manche(match_id):
    conn = db.get_db()
    m = conn.execute("SELECT * FROM match WHERE id = ?", (match_id,)).fetchone()
    if not m or m["statut"] != "a_jouer":
        return jsonify({"erreur": "Ce match n'est pas saisissable."}), 400
    t = conn.execute("SELECT * FROM tournoi WHERE id = ?", (m["tournoi_id"],)).fetchone()
    mode, sous_mode = t["mode"], t["sous_mode"]

    data = request.get_json(force=True, silent=True) or {}
    lj1 = [str(z) for z in data.get("lancers_j1", [])]
    lj2 = [str(z) for z in data.get("lancers_j2", [])]
    if mode == "toujours_plus" and (not lj1 or not lj2):
        return jsonify({"erreur": "Les deux joueurs doivent saisir leurs lancers."}), 400
    if not lj1 and not lj2:
        return jsonify({"erreur": "Aucun lancer saisi."}), 400

    etat = etat_match(conn, m)
    numero = etat["prochaine_manche"]
    if numero > logique.NB_MANCHES:
        return jsonify({"erreur": "Les 10 manches sont déjà jouées."}), 400

    resultats = {}
    try:
        for jid, zones in ((m["joueur1_id"], lj1), (m["joueur2_id"], lj2)):
            if not zones:
                continue
            e = etat["joueurs"][jid]
            r = logique.calculer_manche(
                mode, sous_mode, zones,
                reste_avant=e["reste"], max_depuis_rate=e["max_rate"],
            )
            with conn:
                cur = conn.execute(
                    "INSERT INTO manche (match_id, numero, joueur_id, score, bust, cloturee) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (match_id, numero, jid, r["score"], int(r["bust"]), int(r["cloturee"])),
                )
                mid = cur.lastrowid
                for i, (zone, brut, retenus) in enumerate(r["details"], start=1):
                    conn.execute(
                        "INSERT INTO lancer (manche_id, numero, zone, points_bruts, points_retenus) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (mid, i, zone, brut, retenus),
                    )
            resultats[str(jid)] = {
                "score": r["score"], "bust": r["bust"], "cloturee": r["cloturee"],
                "victoire": r["victoire"], "reste_apres": r["reste_apres"],
                "details": [{"zone": z, "brut": b, "retenus": rt} for z, b, rt in r["details"]],
            }
    except ValueError as exc:
        return jsonify({"erreur": str(exc)}), 400

    # le match est-il terminé ?
    nouvel = etat_match(conn, m)
    termine = numero >= logique.NB_MANCHES
    if mode != "toujours_plus":
        for jid in (m["joueur1_id"], m["joueur2_id"]):
            if nouvel["joueurs"][jid]["victoire"]:
                termine = True
    vainqueur = None
    if termine:
        e1 = nouvel["joueurs"][m["joueur1_id"]]
        e2 = nouvel["joueurs"][m["joueur2_id"]]
        v, p1, p2, mg = logique.cloturer_match(
            mode, e1["total"], e2["total"],
            None if mode == "toujours_plus" else e1["reste"],
            None if mode == "toujours_plus" else e2["reste"],
            e1["victoire"], e2["victoire"],
            e1["manche_victoire"] or e2["manche_victoire"],
        )
        vid = m["joueur1_id"] if v == "j1" else (m["joueur2_id"] if v == "j2" else None)
        with conn:
            conn.execute(
                "UPDATE match SET statut = 'termine', vainqueur_id = ?, points_match_j1 = ?, "
                "points_match_j2 = ?, manches_gagnantes = ?, date_fin = ? WHERE id = ?",
                (vid, p1, p2, mg, maintenant(), match_id),
            )
        vainqueur = {"vainqueur_id": vid, "points_j1": p1, "points_j2": p2,
                     "manches_gagnantes": mg}

    return jsonify({
        "numero": numero,
        "resultats": resultats,
        "termine": termine,
        "vainqueur": vainqueur,
        "etat": {str(k): {"total": v["total"], "reste": v["reste"]}
                 for k, v in nouvel["joueurs"].items()},
    })


NOMS_MODES = {"toujours_plus": "Toujours plus", "501": "501", "301": "301"}
NOMS_SOUS_MODES = {"normal": "Normal", "sadique": "Sadique"}


@app.route("/hall-of-fame")
def hall_of_fame():
    """6 Hall of Fame : un par combinaison mode x sous-mode."""
    conn = db.get_db()
    sections = []
    for mode in logique.MODES:
        for sm in logique.SOUS_MODES:
            if mode == "toujours_plus":
                lignes = hof_toujours_plus(conn, sm)
            else:
                lignes = hof_cible(conn, int(mode), sm)
            sections.append({
                "mode": mode,
                "mode_nom": NOMS_MODES[mode],
                "sous_mode": sm,
                "sous_mode_nom": NOMS_SOUS_MODES[sm],
                "lignes": lignes,
            })
    return render_template("hall_of_fame.html", sections=sections)


@app.route("/historique")
def historique():
    conn = db.get_db()
    tournois = conn.execute("SELECT * FROM tournoi ORDER BY id DESC").fetchall()
    return render_template("historique.html", tournois=tournois)


if __name__ == "__main__":
    db.init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
