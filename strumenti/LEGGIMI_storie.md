# Storie con voce (formula scelta dall'utente il 28-29/12/2026)

Ogni lezione lampo si prepara anche come storia Instagram 1080x1920, con più scene mentre la voce spiega:
1. aggancio: una domanda o un numero forte, la risposta "alla fine";
2. il concetto in parole semplici (catena o testo grande);
3. 3-5 scene in cui il grafico si allunga sui momenti chiave, con fumetto e riquadro;
4. perché ti riguarda;
5. CONCLUSIONE: come comportarsi secondo i 4 pilastri (protezione, debiti, investimenti, pianificazione) e una frase finale grande.
Durata massima 60 secondi. Mai promettere rendimenti; "non è consulenza finanziaria" nelle fonti.

Strumenti:
- strumenti/storia.py spec.json cartella → storia.mp4 e scena-NN.png (vedi la docstring).
- strumenti/voce.py spec.json parlato.json cartella_voce [campione.flac] → parlato.wav e durate delle scene (una frase per scena).
  Poi: python3 strumenti/storia.py spec.json cartella && ffmpeg -i storia.mp4 -i parlato.wav -c:v copy -c:a aac -b:a 160k -shortest storia_voce.mp4
- Controllo: trascrivere ogni frase (cartella_voce/frasi/NN.wav) con Whisper e rigenerare quelle sbagliate (cancellare il file NN.wav e rilanciare voce.py con un altro SEME).

Installazione su un container nuovo (serve l'ambiente "radar-macro", che abilita Hugging Face):
  python3 -m venv /tmp/cb && /tmp/cb/bin/pip install chatterbox-tts "setuptools<81"
  campione: https://storage.googleapis.com/chatterbox-demo-samples/mtl_prompts/it_m1.flac (o la registrazione dell'utente)
  Whisper per il controllo: pip install sherpa-onnx==1.12.40 e
  https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2
