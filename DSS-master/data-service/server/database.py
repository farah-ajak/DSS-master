import os
import requests
from datetime import datetime, timezone

INFLUXDB_URL = os.getenv(
    "INFLUXDB_URL",
    "http://host.containers.internal:8181" # could be changed to "http://influxdb:8181"
)
INFLUXDB_DATABASE = "dss"
INFLUXDB_TOKEN = os.environ["INFLUXDB3_AUTH_TOKEN"]

# Datenbankfehler
class DatabaseError(Exception):
    pass


# Messung in InfluxDB speichern
def write_to_influxdb(data):

    machine = data["machine"]
    temperature = float(data["temperature"])

    # Sonderzeichen behandeln
    machine = (
        machine.replace("\\", "\\\\")
        .replace(" ", "\\ ")
        .replace(",", "\\,")
        .replace("=", "\\=")
    )

    # Zeitstempel konvertieren
    timestamp = datetime.fromisoformat(data["timestamp"])

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)

    timestamp_ms = int(timestamp.timestamp() * 1000)

    # Messwerte vorbereiten
    fields = f"temperature={temperature}"

    if "sample" in data:
        fields += f",sample={int(data['sample'])}i"

    # InfluxDB Line Protocol
    line = (
        f"measurements,machine={machine} "
        f"{fields} {timestamp_ms}"
    )

    # HTTP-Anfrage an InfluxDB
    try:
        response = requests.post(
            f"{INFLUXDB_URL}/api/v3/write_lp",
            params={
                "db": INFLUXDB_DATABASE,
                "precision": "millisecond"
            },
            headers={
                "Authorization": f"Bearer {INFLUXDB_TOKEN}",
                "Content-Type": "text/plain"
            },
            data=line,
            timeout=2
        )

        response.raise_for_status()

    #Replace with other print befehle for better error handling 
    #except requests.RequestException as error:
        #raise DatabaseError("InfluxDB write failed") from error

    except requests.HTTPError as error:
        raise DatabaseError(
            f"InfluxDB HTTP error: "
            f"{error.response.status_code} - "
            f"{error.response.text}"
        ) from error

    except requests.ConnectionError as error:
        raise DatabaseError(
            f"InfluxDB connection failed: {error}"
        ) from error

    except requests.Timeout as error:
        raise DatabaseError(
            "InfluxDB request timed out"
        ) from error

    except requests.RequestException as error:
        raise DatabaseError(
            f"InfluxDB write failed: {error}"
        ) from error
    

    print(f"InfluxDB: measurement stored: {line}")