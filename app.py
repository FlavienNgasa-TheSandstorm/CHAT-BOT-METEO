from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import requests
import json
import uuid
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'meteo_bot_secret_key_2024'
CORS(app)

# URL de votre serveur Rasa
RASA_API_URL = 'http://localhost:5005/webhooks/rest/webhook'

@app.route('/')
def home():
    # Générer un ID unique pour la session
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    try:
        user_message = request.json['message']
        user_id = session.get('user_id', 'default_user')
        
        print(f"Message de {user_id}: {user_message}")
        
        # Envoyer le message à Rasa
        response = requests.post(
            RASA_API_URL,
            json={
                "sender": user_id,
                "message": user_message
            },
            timeout=10  # Timeout de 10 secondes
        )
        response.raise_for_status()
        
        # Récupérer la réponse de Rasa
        rasa_response = response.json()
        
        if rasa_response:
            bot_message = rasa_response[0]['text']
            
            # Vérifier si la réponse contient des données météo structurées
            weather_data = None
            if 'weather_data' in rasa_response[0]:
                weather_data = rasa_response[0]['weather_data']
            elif 'custom' in rasa_response[0] and 'weather_data' in rasa_response[0]['custom']:
                weather_data = rasa_response[0]['custom']['weather_data']
            
            # Préparer la réponse
            response_data = {
                "response": bot_message,
                "timestamp": datetime.now().strftime("%H:%M:%S"),
                "success": True
            }
            
            # Ajouter les données météo structurées si disponibles
            if weather_data:
                response_data["weather_data"] = weather_data
            
            return jsonify(response_data)
        else:
            return jsonify({
                "response": "Désolé, je n'ai pas compris votre message. Pouvez-vous reformuler ?",
                "timestamp": datetime.now().strftime("%H:%M:%S"),
                "success": True
            })
    
    except requests.exceptions.Timeout:
        print("Timeout lors de la connexion à Rasa")
        return jsonify({
            "response": "⏱️ Le serveur met trop de temps à répondre. Réessayez dans quelques instants.",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "success": False
        })
    
    except requests.exceptions.ConnectionError:
        print("Erreur de connexion à Rasa")
        return jsonify({
            "response": "🔌 Impossible de se connecter au serveur de chatbot. Vérifiez que Rasa est en cours d'exécution.",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "success": False
        })
    
    except requests.exceptions.RequestException as e:
        print(f"Erreur de requête vers Rasa: {e}")
        return jsonify({
            "response": "⚠️ Erreur de communication avec le serveur de chatbot.",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "success": False
        })
    
    except Exception as e:
        print(f"Erreur générale dans /chat: {e}")
        return jsonify({
            "response": "❌ Une erreur inattendue s'est produite. Veuillez réessayer.",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "success": False
        })

@app.route('/health')
def health_check():
    """Vérifier que Rasa est accessible"""
    try:
        response = requests.post(
            RASA_API_URL,
            json={"sender": "health_check", "message": "ping"},
            timeout=5
        )
        status_info = {
            "status": "connected", 
            "rasa_status": response.status_code,
            "timestamp": datetime.now().isoformat()
        }
        
        # Vérifier si Rasa répond avec un JSON valide
        try:
            rasa_data = response.json()
            status_info["rasa_response"] = "valid"
        except:
            status_info["rasa_response"] = "invalid"
            
        return jsonify(status_info)
    
    except requests.exceptions.Timeout:
        return jsonify({
            "status": "timeout",
            "message": "Rasa ne répond pas dans le délai imparti",
            "timestamp": datetime.now().isoformat()
        }), 503
    
    except requests.exceptions.ConnectionError:
        return jsonify({
            "status": "disconnected",
            "message": "Impossible de se connecter à Rasa",
            "timestamp": datetime.now().isoformat()
        }), 503
    
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": f"Erreur: {str(e)}",
            "timestamp": datetime.now().isoformat()
        }), 503

@app.route('/debug')
def debug_info():
    """Page de débogage pour vérifier l'état du système"""
    info = {
        "flask_app": "running",
        "session_id": session.get('user_id', 'none'),
        "rasa_url": RASA_API_URL,
        "timestamp": datetime.now().isoformat(),
        "endpoints": {
            "health": "/health",
            "chat": "/chat",
            "home": "/"
        }
    }
    return jsonify(info)

@app.route('/test-message', methods=['POST'])
def test_message():
    """Endpoint pour tester l'envoi de messages sans passer par Rasa"""
    try:
        test_data = {
            "response": "🌤️ **Météo pour Paris, France** :\n• Température : 15°C\n• Conditions : Partiellement nuageux\n• Humidité : 65%\n• Vent : 12 km/h\n• Ressenti : 14°C\n• Visibilité : 10 km",
            "weather_data": {
                "location": "Paris, France",
                "temp": 15,
                "condition": "Partiellement nuageux",
                "humidity": 65,
                "wind": 12,
                "feels_like": 14,
                "visibility": 10
            },
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "success": True
        }
        return jsonify(test_data)
    except Exception as e:
        return jsonify({
            "response": f"Erreur de test: {str(e)}",
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "success": False
        })

# Gestion des erreurs 404
@app.errorhandler(404)
def not_found(error):
    return jsonify({
        "error": "Endpoint non trouvé",
        "message": "L'URL demandée n'existe pas sur ce serveur.",
        "timestamp": datetime.now().isoformat()
    }), 404

# Gestion des erreurs 500
@app.errorhandler(500)
def internal_error(error):
    return jsonify({
        "error": "Erreur interne du serveur",
        "message": "Une erreur interne s'est produite. Veuillez réessayer plus tard.",
        "timestamp": datetime.now().isoformat()
    }), 500

if __name__ == '__main__':
    print("=" * 60)
    print("🌐 LANCEMENT DE L'INTERFACE WEB METEOROBOT")
    print("=" * 60)
    print("📱 Interface accessible sur : http://localhost:3000")
    print("🔧 Page de débogage : http://localhost:3000/debug")
    print("❤️  Vérification santé : http://localhost:3000/health")
    print("=" * 60)
    print("⚡ ASSUREZ-VOUS QUE CES SERVICES SONT DÉMARRÉS :")
    print("   • Rasa Actions (port 5055): rasa run actions")
    print("   • Rasa Server (port 5005): rasa run --enable-api --cors '*'")
    print("=" * 60)
    
    app.run(debug=True, port=3000, host='0.0.0.0')
