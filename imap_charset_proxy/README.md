# IMAP Charset-Strip Proxy

Ein schlanker TCP-Proxy, der das `CHARSET`-Token aus IMAP-`SEARCH`/`UID SEARCH`-
Kommandos entfernt und sonst **alles unverändert** durchreicht.

## Wozu?

Der Tobit **David.fx Mail Access Server** beantwortet jede `SEARCH` mit einem
`CHARSET`-Argument mit einer **leeren** Ergebnisliste – obwohl Nachrichten
vorhanden sind. Ein `SEARCH ALL` / `UID SEARCH ALL` **ohne** `CHARSET`
funktioniert dagegen einwandfrei.

**Paperless-ngx** (über `imap_tools`) schickt immer `CHARSET <zeichensatz>` mit –
dadurch kommen seine Suchen bei David leer zurück. Dieser Proxy nimmt das
`CHARSET` heraus, sodass Davids `SEARCH` wieder Treffer liefert.

## Konfiguration

| Option          | Beschreibung                                               | Standard        |
|-----------------|-----------------------------------------------------------|-----------------|
| `upstream_host` | IP/Hostname des David-Servers                             | `192.168.93.1`  |
| `upstream_port` | IMAP-Port von David                                        | `143`           |
| `log_rewrites`  | Protokolliert jede umgeschriebene SEARCH-Zeile            | `true`          |

Der Proxy lauscht auf **Port 1143** (siehe Netzwerk-Einstellungen des Add-ons).

## Paperless-ngx verbinden

Im Paperless-**Mailkonto** (nicht in der Regel):

- **IMAP-Server:** IP deiner Home-Assistant-Instanz (dort läuft der Proxy)
- **IMAP-Port:** `1143`
- **IMAP-Sicherheit:** **Keine Verschlüsselung** (zwingend – sonst kann der Proxy
  die SEARCH-Zeile nicht sehen und nicht umschreiben)
- **Zeichensatz:** egal (wird ohnehin entfernt)

## Kontrolle

Bei aktivem `log_rewrites` erscheint im Add-on-Protokoll bei jedem Abruf:

```
rewrite: <tag> UID SEARCH CHARSET UTF-8 (...) -> <tag> UID SEARCH (...)
```

## Hinweis / Einschränkung

Das `CHARSET` wird generell entfernt. Volltextsuchen mit Nicht-ASCII-Zeichen
würden damit im Default-Zeichensatz des Servers interpretiert. Für den
Paperless-Anwendungsfall (Datums-, Flag- und `ALL`-Kriterien) ist das
irrelevant – David kann `CHARSET`-Suchen ohnehin nicht.
