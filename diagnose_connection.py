"""Key-free connectivity check: sends no credentials, notes, or model requests."""
import urllib.error
import urllib.request
from app import connection_error, USER_AGENT


def main():
    print("Checking HTTPS reachability to api.groq.com without an API key or conversation data…")
    request = urllib.request.Request("https://api.groq.com/openai/v1/models",
                                     headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            print(f"HTTPS connection succeeded (HTTP {response.status}).")
    except urllib.error.HTTPError as exc:
        print(f"HTTPS connection succeeded; server returned HTTP {exc.code}.")
        if exc.code == 401:
            print("401 is expected without credentials. DNS and HTTPS worked; this does not validate your key or inference access.")
        else:
            print("A service/network policy may be restricting access; this check does not validate inference access.")
    except Exception as exc:
        print(connection_error(exc))
    print("No key was read or sent. No inference call was made.")


if __name__ == "__main__":
    main()
