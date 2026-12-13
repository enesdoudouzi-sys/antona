# Pädagogisches Design von Lernsterne

## Ziel und Grenzen

Lernsterne ist eine spielerische Übungsanwendung für die Grundschule mit einem Schwerpunkt auf Klasse 2. Die Aufgaben sind ergänzendes Übungsmaterial, keine Diagnose, Benotung oder unabhängige Prüfung eines Lehrplans. KI-generierte Aufgaben können Fehler enthalten und müssen vor einem Einsatz mit Kindern von Erwachsenen stichprobenartig geprüft werden.

## Gestaltungsprinzipien

1. **Ein klares Lernziel pro Aufgabe.** Aufgaben verwenden kurze, konkrete Sätze. Bei jüngeren Kindern beginnen Sachaufgaben mit vertrauten Situationen; Hinweise unterstützen einen nächsten Denkschritt, ohne die Lösung vorwegzunehmen.
2. **Kindgerechte Herausforderung mit Unterstützung.** Leicht, Mittel und Schwer verändern die Anzahl der Schritte und die Menge der Hilfestellung. Schwierigkeit ist kein Urteil über die Fähigkeit eines Kindes. Kinder können ein Thema oder Spiel selbst auswählen.
3. **Handlungsorientiertes Feedback.** Rückmeldungen nennen eine Strategie oder einen nächsten Schritt. Sie beschämen nicht, vergleichen keine Kinder und schreiben Erfolg keiner angeborenen Begabung zu. Richtige und falsche Antworten erhalten eine kurze Erklärung.
4. **Fehler als Information.** In den normalen Übungsrunden gibt es einen weiteren Versuch; danach wird die Lösung gezeigt und die Aufgabe später erneut angeboten. KI-Aufgaben zeigen nach der Antwort eine Erklärung, weil diese API derzeit eine Antwort pro Aufgabe prüft.
5. **Spiel ohne unnötigen Druck.** Die App setzt für normale Lernaufgaben keine Countdown-Uhr ein. Sterne und Spielmünzen sind individuelle Rückmeldungen, keine Rangliste. Pausen und ein Wechsel der Aktivität bleiben möglich.
6. **Zugang und Wohlbefinden.** Aufgaben sollen mit klaren Bedienelementen und kurzen Texten funktionieren. Audio-Unterstützung und reduzierte Bewegung helfen unterschiedlichen Zugangsbedürfnissen; Bewegungseffekte werden bei entsprechender Systemeinstellung reduziert.
7. **Datenschutz als Standard.** Lernprofile und Fortschritt der normalen App werden im Browser gespeichert. Für die KI-Aufgabengenerierung werden nur Thema, Schwierigkeit und Altersangabe gesendet, kein Profilname. Die KI-Funktion benötigt Internet und einen externen Anbieter.

## KI-Aufgaben-Check

Vor dem Einblenden wird eine generierte Aufgabe auf diese technischen Mindestkriterien geprüft:

- Frage, Hinweis und Erklärung sind vorhanden und begrenzt lang.
- Es gibt genau vier verschiedene Antwortmöglichkeiten.
- Der Hinweis verrät die Lösung nicht absichtlich; die Erklärung nennt einen verständlichen Lösungsweg.
- Die Antwort wird auf dem Server geprüft; die Lösung wird erst nach dem Prüfen zurückgegeben.

Diese Prüfungen sichern keine fachliche Richtigkeit. Ein nächster Qualitätsausbau sollte Beispielaufgaben pro Thema pädagogisch prüfen und die wichtigsten Aufgabenbereiche mit einer Lehrkraft oder erfahrenen Lernbegleitung abstimmen.

## Fachliche Orientierung

- [NAEYC: Developmentally Appropriate Practice](https://www.naeyc.org/resources/position-statements/dap/contents) — berücksichtigt Entwicklung, individuelle Unterschiede und sozialen/kulturellen Kontext; betont spielerisches Lernen.
- [NAEYC: Teaching to Enhance Each Child’s Development and Learning](https://www.naeyc.org/resources/position-statements/dap/enhance-development) — beschreibt Wahlmöglichkeiten, Selbststeuerung und zeitnahes, spezifisches Feedback.
- [CAST: Universal Design for Learning Guidelines 3.0](https://udlguidelines.cast.org/) — Orientierung zu Wahlfreiheit, passenden Herausforderungen, Spiel und handlungsorientiertem Feedback.
- [Education Endowment Foundation: Feedback](https://educationendowmentfoundation.org.uk/education-evidence/teaching-learning-toolkit/feedback) — betont klare, umsetzbare Rückmeldung und weist darauf hin, dass Feedback je nach Gestaltung auch negative Wirkung haben kann.
- [Harvard Center on the Developing Child: Brain-Building Through Play](https://developingchild.harvard.edu/resources/handouts-tools/brainbuildingthroughplay/) — beschreibt, wie spielerische Aktivitäten Aufmerksamkeit, Arbeitsgedächtnis und Selbstregulation üben können.

Diese Quellen liefern Gestaltungsorientierung. Sie stellen keine Zertifizierung oder pädagogische Evaluation von Lernsterne dar.
