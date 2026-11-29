# Libraries
from flask import Flask, jsonify, request
from database import write_to_influxdb, DatabaseError                           #Funktionen, die die Messungen in die InfluxDB schreiben und Fehlerbehandlung implementieren


# Flask Anwendung erstellen
rest_server = Flask(__name__)

latest = {}  # Dictionary zum Speichern der letzten Messung jeder Maschine

# 1. POST: Sensor sendet eine neue Messung

@rest_server.post("/measurements")
def add_measurement():

    data = request.get_json()

    if (
        not isinstance(data, dict)
        or "machine" not in data
        or "timestamp" not in data
        or "temperature" not in data
    ):
        print("POST failed: invalid measurement received")
        return jsonify({"error": "Invalid measurement"}), 400

    # Messung in InfluxDB speichern
    try:
        write_to_influxdb(data)

    except (ValueError, TypeError, AttributeError):
        return jsonify({
            "error": "Invalid measurement"
        }), 400

    except DatabaseError as error:
        print(f"InfluxDB error: {error}")

        return jsonify({
            "error": "Database write failed"
    }), 503

    # Letzte Messung lokal speichern
    latest[data["machine"]] = data

    print(f"POST successful: measurement received for machine {data['machine']}: {data['timestamp']} | {data['temperature']} °C")

    return jsonify(data), 201


# 2. GET: Letzte Messung einer Maschine abrufen
@rest_server.get("/measurements/latest")
def get_latest_measurement():
    machine = request.args.get("machine")

    if machine not in latest:
        return jsonify({"error": "No measurements found"}), 404

    return jsonify(latest[machine]), 200


# 3. REST Server starten
if __name__ == "__main__":
    rest_server.run(host="0.0.0.0", port=5000)