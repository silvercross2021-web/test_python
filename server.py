import json
from pathlib import Path
from flask import Flask,render_template,request,redirect,flash,url_for


BASE_DIR = Path(__file__).resolve().parent


def loadClubs():
    with open(BASE_DIR / 'clubs.json', encoding='utf-8') as c:
        listOfClubs = json.load(c)['clubs']
        return listOfClubs


def loadCompetitions():
    with open(BASE_DIR / 'competitions.json', encoding='utf-8') as comps:
        listOfCompetitions = json.load(comps)['competitions']
        return listOfCompetitions


app = Flask(__name__)
app.secret_key = 'something_special'

competitions = loadCompetitions()
clubs = loadClubs()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/showSummary',methods=['POST'])
def showSummary():
    # Étape 1: Récupérer l'email soumis depuis le formulaire
    # Avant: on utilisait une liste et on faisait [0] -> provoquait IndexError si email introuvable
    # Correction: utiliser request.form.get avec .strip() pour normaliser la valeur
    email = request.form.get('email', '').strip()

    # Étape 2: Rechercher le club de façon sûre
    # Avant: club = [club for club in clubs if club['email'] == request.form['email']][0]
    # Problème: levait IndexError si la liste était vide.
    # Correction: utiliser next(..., None) pour obtenir None si non trouvé
    club = next((club for club in clubs if club.get('email') == email), None)

    # Étape 3: Si le club n'existe pas, afficher un message lisible et rediriger
    # Avant: l'application plantait avec IndexError et affichait une stack trace.
    # Maintenant: on utilise flash() pour montrer une erreur utilisateur et on redirige vers l'index
    if club is None:
        flash("Adresse e-mail inconnue. Veuillez vérifier votre e-mail et réessayer.")
        return redirect(url_for('index'))

    # Étape 4: Si tout est OK, afficher la page de bienvenue avec les détails du club
    return render_template('welcome.html', club=club, competitions=competitions)


@app.route('/book/<competition>/<club>')
def book(competition,club):
    # Étape 1: Rechercher club et compétition de façon sûre
    # Avant: utilisation de [0] sur des listes filtrées -> IndexError si absent
    # Correction: next(..., None) pour retourner None si non trouvé
    foundClub = next((c for c in clubs if c.get('name') == club), None)
    foundCompetition = next((c for c in competitions if c.get('name') == competition), None)

    # Étape 2: Si tout existe, afficher la page de réservation
    if foundClub and foundCompetition:
        return render_template('booking.html', club=foundClub, competition=foundCompetition)

    # Étape 3: En cas d'erreur, informer l'utilisateur et rediriger proprement
    flash("Club ou compétition introuvable. Veuillez revenir en arrière et réessayer.")
    return redirect(url_for('index'))


@app.route('/purchasePlaces',methods=['POST'])
def purchasePlaces():
    # Étape 1: Récupérer la compétition et le club en toute sécurité
    # Avant: liste[index] -> IndexError possible
    competition = next((c for c in competitions if c.get('name') == request.form.get('competition')), None)
    club = next((c for c in clubs if c.get('name') == request.form.get('club')), None)

    # Étape 2: Vérifier l'existence
    if competition is None or club is None:
        flash('Club ou compétition introuvable. Opération annulée.')
        return redirect(url_for('index'))

    # Étape 3: Valider le nombre de places fourni par l'utilisateur
    try:
        placesRequired = int(request.form.get('places', 0))
    except ValueError:
        flash('Nombre de places invalide.')
        return redirect(url_for('index'))

    # Étape 4: Empêcher les valeurs non positives
    if placesRequired <= 0:
        flash('Veuillez sélectionner au moins 1 place.')
        return redirect(url_for('index'))

    # Nouvelle validation métier 1: Limite maximum par réservation (par exemple 12)
    MAX_PLACES_PER_BOOKING = 12
    if placesRequired > MAX_PLACES_PER_BOOKING:
        flash(f'Vous ne pouvez pas réserver plus de {MAX_PLACES_PER_BOOKING} places par réservation.')
        return redirect(url_for('index'))

    # Nouvelle validation métier 2: Vérifier qu'il reste assez de places dans la compétition
    try:
        available_places = int(competition.get('numberOfPlaces', 0))
    except Exception:
        flash('Information invalide sur le nombre de places disponibles.')
        return redirect(url_for('index'))
    if placesRequired > available_places:
        flash(f'Il n\'y a pas assez de places disponibles. Places restantes: {available_places}.')
        return redirect(url_for('index'))

    # Nouvelle validation métier 3: Vérifier que le club a assez de points (1 place = 1 point)
    try:
        club_points = int(club.get('points', 0))
    except Exception:
        flash('Information invalide sur les points du club.')
        return redirect(url_for('index'))
    if placesRequired > club_points:
        flash(f'Points insuffisants: vous avez {club_points} points, mais vous demandez {placesRequired} places.')
        return redirect(url_for('index'))

    # Si toutes les validations passent, appliquer les modifications
    try:
        competition['numberOfPlaces'] = available_places - placesRequired
        club['points'] = club_points - placesRequired
    except Exception:
        flash('Impossible de mettre à jour la réservation.')
        return redirect(url_for('index'))

    # Étape 5: Mettre à jour le nombre de places restantes en protégeant contre les erreurs
    try:
        competition['numberOfPlaces'] = int(competition.get('numberOfPlaces', 0)) - placesRequired
    except Exception:
        flash('Impossible de mettre à jour le nombre de places.')
        return redirect(url_for('index'))

    # Étape 6: Succès
    flash('Réservation réussie !')
    return render_template('welcome.html', club=club, competitions=competitions)


# TODO: Add route for points display


@app.route('/logout')
def logout():
    return redirect(url_for('index'))



if __name__ == '__main__':
    app.run(debug=True)