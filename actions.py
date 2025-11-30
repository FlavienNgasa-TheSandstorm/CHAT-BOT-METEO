from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
import requests
import re

class ActionDonnerMeteo(Action):
    def name(self) -> Text:
        return "action_donner_meteo"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        # Récupérer la ville depuis les entités
        ville = tracker.get_slot("ville")
        
        if not ville:
            dispatcher.utter_message(text="Je n'ai pas compris la ville. Pouvez-vous répéter ? Exemple: 'Météo à Paris' ou 'Quel temps à Tokyo'")
            return []
        
        # Nettoyer le nom de la ville
        ville_clean = self.nettoyer_nom_ville(ville)
        
        # Clé API WeatherAPI - ⚠️ REMPLACEZ PAR VOTRE CLÉ RÉELLE !
        API_KEY = "c04978a0f4114253bcd00120253110"  # Obtenez une clé gratuite sur weatherapi.com
        url = f"http://api.weatherapi.com/v1/current.json?key={API_KEY}&q={ville_clean}&lang=fr"
        
        try:
            print(f"🔍 Requête météo pour: {ville} (URL: {url})")
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if response.status_code == 200:
                # Extraire les informations météo
                location = data['location']['name']
                country = data['location']['country']
                temp_c = data['current']['temp_c']
                condition = data['current']['condition']['text']
                humidity = data['current']['humidity']
                wind_kph = data['current']['wind_kph']
                feels_like = data['current']['feelslike_c']
                visibility = data['current']['vis_km']
                pressure = data['current']['pressure_mb']
                
                # Préparer les données structurées pour l'interface
                weather_data = {
                    "location": f"{location}, {country}",
                    "temp": temp_c,
                    "condition": condition,
                    "humidity": humidity,
                    "wind": wind_kph,
                    "feels_like": feels_like,
                    "visibility": visibility,
                    "pressure": pressure
                }
                
                # Message pour l'interface normale
                message = (
                    f"🌤️ **Météo pour {location}, {country}** :\n"
                    f"• Température : {temp_c}°C\n"
                    f"• Conditions : {condition}\n"
                    f"• Humidité : {humidity}%\n"
                    f"• Vent : {wind_kph} km/h\n"
                    f"• Ressenti : {feels_like}°C\n"
                    f"• Visibilité : {visibility} km\n"
                    f"• Pression : {pressure} hPa"
                )
                
                # Envoyer le message avec les données structurées
                dispatcher.utter_message(
                    text=message,
                    weather_data=weather_data
                )
                
            else:
                error_msg = self.get_error_message(data, ville)
                dispatcher.utter_message(text=error_msg)
                
        except requests.exceptions.Timeout:
            dispatcher.utter_message(
                text=f"⏱️ Délai d'attente dépassé pour {ville}. Le service météo est temporairement indisponible."
            )
        except requests.exceptions.ConnectionError:
            dispatcher.utter_message(
                text="🔌 Erreur de connexion. Vérifiez votre connexion internet."
            )
        except Exception as e:
            print(f"❌ Erreur API pour {ville}: {e}")
            dispatcher.utter_message(
                text=f"❌ Impossible d'obtenir la météo pour '{ville}'. Vérifiez l'orthographe ou essayez une autre ville."
            )
        
        return []
    
    def nettoyer_nom_ville(self, ville: str) -> str:
        """Nettoie et formate le nom de la ville pour l'API"""
        # Supprimer les caractères spéciaux indésirables mais garder les lettres accentuées
        ville = re.sub(r'[^\w\s\-àâäéèêëîïôöùûüçÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ]', '', ville)
        # Remplacer les espaces par %20 pour l'URL
        ville = ville.replace(' ', '%20')
        return ville
    
    def get_error_message(self, data: dict, ville: str) -> str:
        """Génère des messages d'erreur plus informatifs"""
        if 'error' in data:
            code = data['error'].get('code', 0)
            message = data['error'].get('message', 'Erreur inconnue')
            
            if code == 1006:
                return f"📍 Ville '{ville}' non trouvée. Vérifiez l'orthographe ou essayez avec le pays (ex: 'Paris, France')."
            elif code == 2006:
                return "🔑 Clé API invalide. Veuillez configurer une clé API valide sur weatherapi.com"
            elif code == 2007:
                return "📊 Limite d'utilisation de l'API atteinte. Réessayez plus tard ou passez à un plan supérieur."
            elif code == 2008:
                return "🔒 Clé API désactivée. Veuillez vérifier votre compte WeatherAPI."
            elif code == 1003:
                return "❌ Nom de ville manquant. Spécifiez une ville (ex: 'météo Paris')."
            else:
                return f"❌ Erreur API ({code}): {message}"
        else:
            return f"❌ Impossible d'obtenir la météo pour '{ville}'. Vérifiez l'orthographe ou essayez une autre ville."

# Action de bienvenue personnalisée
class ActionAccueillir(Action):
    def name(self) -> Text:
        return "action_accueillir"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        message = (
            "🌍 Bienvenue dans votre assistant météo global !\n\n"
            "Je peux vous donner la météo de n'importe quelle ville dans le monde.\n\n"
            "🌆 **Exemples de villes à essayer:**\n"
            "• Paris, France\n"
            "• Dakar, Sénégal\n" 
            "• Tokyo, Japon\n"
            "• New York, USA\n"
            "• Londres, UK\n"
            "• Sydney, Australie\n\n"
            "Dites-moi simplement: \"Quel temps à [ville]\" ou \"Météo [ville]\""
        )

        dispatcher.utter_message(text=message)
        return []

# Action pour gérer les problèmes de compréhension
class ActionFallback(Action):
    def name(self) -> Text:
        return "action_fallback"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        message = (
            "🤔 Je n'ai pas bien compris votre demande.\n\n"
            "Pour obtenir la météo, essayez l'une de ces formulations:\n"
            "• \"Météo à Paris\"\n"
            "• \"Quel temps fait-il à Tokyo ?\"\n"
            "• \"Donne-moi la météo de Londres\"\n"
            "• \"Conditions à New York\"\n\n"
            "N'hésitez pas à préciser le pays si la ville n'est pas trouvée !"
        )

        dispatcher.utter_message(text=message)
        return []
