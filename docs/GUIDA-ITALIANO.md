# Guida pratica ad andrea

Questa guida accompagna un insegnante dalla preparazione del primo archivio alla revisione e alla stampa di una lezione o di una verifica. Non serve saper programmare: **scrivi le richieste a Claude Code o Codex e lascia che sia l’assistente a eseguire i comandi**.

> Andrea è ancora in fase iniziale. Controlla sempre materiali, citazioni, esercizi e soluzioni prima di usarli in classe. L’assistente aiuta a preparare il lavoro; le decisioni didattiche e l’approvazione finale sono tue.

## Il percorso in breve

1. Apri la cartella di andrea in Claude Code o Codex e chiedi di creare il tuo archivio.
2. Metti i tuoi file nella cartella `1-Materials` e chiedi di prepararli.
3. Controlla con l’assistente che i testi siano stati letti correttamente.
4. Chiedi una lezione, una verifica o una scheda e approva prima la scaletta.
5. Rivedi la bozza, chiedi modifiche e approva il documento quando sei soddisfatto.
6. Chiedi la versione per gli studenti in Word o PDF e controllala prima di stamparla.

In qualsiasi momento puoi scrivere: **«Che cosa devo fare adesso?»**. Se hai più archivi, indica a quale ti riferisci.

## 1. Prima di iniziare

Ti servono **Claude Code oppure Codex**, la cartella di andrea e una connessione per il primo avvio. Obsidian è facoltativo: serve a navigare note e collegamenti in modo più comodo, ma non è necessario per usare andrea.

L’assistente controlla se sono presenti `uv` e Git, due strumenti gratuiti necessari. Se mancano, ti spiega il problema e chiede prima di installarli. Il primo avvio può richiedere qualche minuto perché scarica i componenti necessari. Se un computer scolastico blocca un’installazione, chiedi supporto al personale IT.

### Privacy, diritti e copie di sicurezza

- Non inserire nomi di alunni, voti personali, diagnosi o altri dati personali degli studenti. Puoi indicare esigenze generali, per esempio «carattere leggibile e spazio per scrivere».
- Usa solo materiali che sei autorizzato a elaborare con il servizio di intelligenza artificiale scelto. I file restano sul computer, ma **i brani letti dall’assistente vengono inviati al servizio AI**. Anche una richiesta di generazione immagini può essere inviata al relativo servizio.
- Le versioni salvate non includono i file originali in `1-Materials` né le esportazioni in `5-Exports`. Conserva copie di sicurezza separate degli originali e dei file esportati.
- L’archivio può contenere testo estratto dai tuoi materiali, anche nella cronologia. Non caricarlo o condividerlo senza controllare contenuto, privacy e diritti.

## 2. Crea il tuo archivio

Apri la cartella di andrea in Claude Code o Codex. Puoi copiare questa richiesta, completare ciò che sai e lasciare vuote le righe non necessarie:

```text
Prepara il mio archivio andrea.
- Nome: [per esempio: Italiano 1ª media]
- Materia: [...]
- Studenti: [età o classe, senza nomi]
- Lingua di lezioni e verifiche: [...]
- Durata abituale delle lezioni: [...]
- Verifiche: [durata e scala di voto, se già decise]
- Esigenze generali della classe: [...]
```

L’assistente chiederà solo le informazioni indispensabili che mancano, creerà l’archivio e ti comunicherà **il percorso esatto della cartella `1-Materials`**. Non chiedergli di inizializzare una cartella che contiene già altri file: scegli una cartella nuova.

Un *vault* è semplicemente la cartella del tuo archivio. Dopo la creazione puoi aprire direttamente quella cartella in Claude Code o Codex. Se l’assistente segnala che le sue istruzioni devono essere aggiornate, puoi chiedergli di farlo con `refresh`.

### Preferenze e linee guida esistenti

Spiega come insegni: livello linguistico, durata, tipi di attività, criteri di valutazione, esigenze di accessibilità, stile delle schede e uso di immagini. L’assistente le riassume nel profilo e nelle preferenze del tuo archivio.

Se possiedi già un file Markdown (`.md`) con le tue linee guida, puoi dire:

```text
Leggi questo file di linee guida: [percorso del file].
Aiutami a controllarlo e importalo nel mio profilo didattico.
```

Una volta importato, il testo si trova in `Guide/Teaching-notes.md` ed è modificabile. L’importazione **non sostituisce** un file con lo stesso nome già presente: in quel caso chiedi all’assistente di mostrarti le note esistenti e concorda come aggiornarle. Controlla prima che il file non contenga dati personali degli studenti. Le tue linee guida restano private nel tuo archivio: non vengono pubblicate nel progetto.

Quando in seguito vuoi aggiungere una preferenza valida anche per il futuro, dillo chiaramente, per esempio: **«Da ora in poi usa sempre consegne brevi»**. L’assistente propone la regola e la salva solo con il tuo consenso. Puoi sempre rivederla o cambiarla.

## 3. Aggiungi i materiali

Metti nella cartella `1-Materials` ciò su cui vuoi lavorare, per esempio:

- capitoli di un libro, dispense o testi in PDF;
- programma, curricolo o indicazioni utili;
- un esempio di buona lezione o verifica;
- file di testo o Markdown con i contenuti da usare.

Usa nomi comprensibili, come `Scienze - capitolo 2.pdf`. Meglio iniziare con pochi file importanti, poi aggiungerne altri. Se hai un libro molto grande, puoi chiedere di iniziare dai capitoli che insegnerai per primi.

**Appunti di un progetto precedente:** mettili in una sottocartella distinta di `1-Materials` e spiega all’assistente che sono appunti. Può usarli come **guide per trovare le pagine**, ma non come prove da citare al posto dei materiali originali. Se un appunto non corrisponde al libro o all’edizione disponibile, chiedi di segnalarlo. Una richiesta più dettagliata è disponibile nel [prompt per preparare materiali con note precedenti](../prompts/prepare-materials-with-earlier-notes.md).

Non modificare manualmente `4-Approved`, `.andrea` o le copie dei materiali per conto dell’assistente. Se vuoi spostare o rimuovere un originale, fallo tu e poi informa l’assistente.

## 4. Prepara e controlla i materiali

Quando i file sono nella cartella, scrivi:

```text
Prepara i miei materiali. Inizia dai capitoli [indica i capitoli, se vuoi].
La cartella [nome, se presente] contiene miei appunti precedenti: usali solo come guide.
```

L’assistente legge i file, crea passaggi ricercabili e note sugli argomenti, con riferimenti alle fonti. Per i PDF grandi può lavorare in blocchi e riprendere dopo un’interruzione. Chiedigli quali parti sono pronte e quali mancano prima di usare un capitolo non ancora preparato.

### Scegli come leggere i PDF

La lettura di base è adatta soprattutto ai PDF con testo selezionabile. Scansioni, formule, tabelle e alcuni documenti Word o PowerPoint possono richiedere **Docling**, una lettura opzionale più avanzata. L’assistente deve spiegarti che il primo download può essere grande, richiedere molto tempo e occupare diversi gigabyte, e chiedere il tuo consenso prima di usarlo. Anche con Docling il risultato va controllato: non è garantito che ogni formula, tabella o scansione sia corretta.

Chiedi un rapporto chiaro:

```text
Dimmi quali file o pagine non sei riuscito a leggere,
quali avvisi hai trovato e quali argomenti sono pronti.
```

Fai confrontare alcuni passaggi con gli originali, soprattutto dove ci sono formule, immagini e tabelle. Se una pagina è vuota, sbagliata o illeggibile, non usarla come fonte finché non è stata corretta o sostituita. Il numero della pagina nel PDF può essere diverso dal numero stampato sul libro.

Se la lettura si interrompe, chiedi **«Continua a preparare i materiali»**. Se aggiungi o cambi un file, chiedi **«Aggiorna i materiali»** e fai ricontrollare le citazioni che potrebbero non corrispondere più.

## 5. Chiedi una lezione

Una buona richiesta indica tema, classe, durata, cosa gli studenti sanno già e risultato desiderato. Per esempio:

```text
Prepara una lezione di 45 minuti su [argomento] per [classe o età].
Gli studenti sanno già [prerequisiti].
Usa [capitolo o materiali] e proponi attività accessibili, con tempi e obiettivi.
Segnalami ciò che non è coperto dai miei materiali.
```

Prima di scrivere la lezione completa, l’assistente ti mostra una **scaletta**. Controlla obiettivi, tempi, difficoltà e lacune; chiedi modifiche oppure conferma. Per una piccola correzione di un testo esistente, la scaletta può non essere necessaria.

Se le fonti non coprono una parte, decidi tu se ometterla, aggiungere un file oppure usare conoscenze generali, che devono essere chiaramente distinte dai tuoi materiali. Non lasciare che l’assistente inventi una fonte o una pagina.

## 6. Chiedi esercizi e schede illustrate

Puoi chiedere una scheda già pensata per la stampa:

```text
Crea una scheda per [classe] su [argomento], da usare per circa [minuti].
Inizia con esercizi semplici, poi aumenta gradualmente la difficoltà.
Prevedi [immagini / abbinamenti / dialogo / gioco], spazio per rispondere
e una versione separata con soluzioni e note per il docente.
Usa uno stile leggibile anche in bianco e nero.
```

Le immagini dovrebbero aiutare a capire o svolgere l’attività. Puoi fornire una tua immagine, chiedere un disegno semplice oppure, se il tuo assistente dispone di uno strumento adatto, chiedere un’illustrazione generata. La disponibilità degli strumenti varia tra Claude Code e Codex: se non c’è un’immagine adatta, l’assistente può comunque preparare una scheda testuale. Controlla che l’immagine sia appropriata, leggibile e non mostri la risposta.

Per l’esportazione PDF, le immagini devono essere file locali nell’archivio. L’assistente può importare PNG o JPEG nella cartella delle bozze senza sovrascrivere un’immagine esistente. Le immagini inserite nelle note Obsidian, per esempio `![[immagini/disegno.jpg|300]]`, possono essere incluse nel PDF: se più immagini hanno lo stesso nome, indica il percorso completo all’interno dell’archivio. Gli incorporamenti di note o PDF non sono inseriti automaticamente: l’esportazione li segnala perché tu possa adattare la bozza. Chiedi di annotare nelle note del docente l’origine dell’immagine e le eventuali attribuzioni. **Non usare immagini di alunni reali o dati personali.**

Puoi vedere [un esempio di scheda PDF](../examples/worksheet-example.pdf); è una dimostrazione, non un modello obbligatorio per tutte le classi.

## 7. Chiedi una verifica

Specifica quali argomenti sono già stati svolti, la durata, il livello e, se li desideri, numero e tipo di domande, punteggi, soluzioni, criteri di correzione e misure di accessibilità:

```text
Prepara una verifica di [durata] per [classe] su [argomenti già svolti].
Usa i materiali [indica le fonti]. Vorrei [tipi di domanda] per un totale
di [punteggio]. Prepara anche soluzioni e criteri di correzione per il docente.
Mostrami prima una scaletta con tempi, domande e punteggi.
```

Controlla che le domande siano chiare, pertinenti a ciò che è stato insegnato e risolvibili; verifica che punteggi e soluzioni tornino. Se serve una versione facilitata, chiedila esplicitamente e indica quali adattamenti vuoi. Andrea non stabilisce automaticamente se una prova è pedagogicamente valida o conforme a una normativa.

## 8. Rivedi le fonti e la bozza

Le nuove bozze stanno in `3-Drafts`. Chiedi all’assistente di aprirle, spiegarti le scelte e verificare le citazioni. Puoi dire, per esempio:

- «Mostrami da quali pagine proviene questa spiegazione.»
- «Rendi più semplice la domanda 3 senza cambiare l’obiettivo.»
- «Controlla le soluzioni e il totale dei punti.»
- «Questa parte non è nei miei materiali: indicalo chiaramente.»

Il controllo automatico può verificare se un riferimento a un passaggio esiste e corrisponde alla fonte registrata; **non dimostra che il passaggio sostenga davvero la frase**, né che la lezione sia corretta. Apri quindi i brani e gli originali quando necessario. Chiedi di correggere riferimenti non più validi, fonti mancanti e risultati incerti.

## 9. Approva e prepara i file da distribuire

Quando hai letto e accettato il documento, dillo in modo esplicito, per esempio: **«Approvo questa scheda»**. Solo allora l’assistente può approvarla; la copia approvata si trova in `4-Approved`. Per modificarla successivamente, chiedi di creare una nuova bozza e rivederla. Un’eventuale sostituzione del documento approvato richiede una tua indicazione esplicita.

Chiedi poi ciò che ti serve:

```text
Esporta la versione per gli studenti in PDF e quella completa per il docente.
Controlla che nel file studenti non compaiano soluzioni o note del docente.
```

È disponibile anche l’esportazione Word, ma la presenza delle immagini nel file Word non è garantita: controlla il risultato e usa il PDF se ti servono le illustrazioni. Per il PDF può essere necessario installare il componente opzionale WeasyPrint e, su alcuni computer, librerie di sistema. La sezione per il docente deve essere separata nella bozza da una riga contenente solo `%%teacher-only%%`; l’assistente se ne occupa quando prepara il documento. Se il separatore manca, l’esportazione studenti può essere rifiutata.

Se parti da una vecchia nota che mescola esercizi e soluzioni, chiedi all’assistente di proporti cosa mettere nelle due versioni. Dopo il tuo accordo, deve preparare una **nuova bozza** con il contenuto per gli studenti separato da quello per il docente, lasciando intatta la nota originale. Non basta aggiungere il separatore alla fine: potrebbe lasciare le risposte nella parte per gli studenti.

I file esportati vanno in `5-Exports`. Apri il file studenti e **controlla ogni pagina**: niente risposte, testi tagliati o immagini mancanti; carattere leggibile, spazio sufficiente per scrivere, numeri di pagina e risultato comprensibile anche in bianco e nero. Controlla separatamente che le soluzioni del docente siano complete e corrette. Se qualcosa non va, chiedi una correzione e una nuova esportazione.

## 10. Salva un punto di riferimento o torna indietro

Quando una fase funziona bene, puoi chiedere:

```text
Salva un punto di riferimento chiamato «Materiali pronti».
```

Andrea esegue dei controlli prima di creare il punto di riferimento e può rifiutarlo se ci sono citazioni o documenti approvati con problemi. Chiedi di spiegare l’errore e aiutarti a correggerlo.

Se vuoi tornare a una versione precedente, chiedi **«Mostrami le versioni salvate»**. L’assistente deve mostrarti un’anteprima di ciò che cambierebbe e attendere un tuo sì prima di procedere. Se nel frattempo cambi dei file, chiedi una nuova anteprima prima di confermare. Il ritorno crea un nuovo salvataggio e in genere può essere annullato, ma non sostituisce una copia di sicurezza degli originali o degli esportati.

## 11. Quando qualcosa non funziona

| Situazione | Che cosa chiedere o controllare |
| --- | --- |
| Non so da dove ripartire | «Che cosa devo fare adesso?»; indica l’archivio se ne hai più di uno. |
| Il PDF è una scansione o una pagina è vuota | Chiedi quali pagine sono illeggibili; valuta la lettura opzionale con Docling e verifica gli originali. |
| Una tabella o formula è sbagliata | Confronta con la pagina originale; non usare quel contenuto finché non è affidabile. |
| Una fonte è stata spostata o rimossa | Spiega all’assistente che cosa è successo. Se non vuoi più usarla, chiedi l’anteprima di rimozione e conferma solo dopo averla letta; poi rivedi le citazioni interessate. Il testo può restare nelle versioni precedenti. |
| Una citazione non è più valida | Chiedi di trovare il nuovo passaggio nei materiali e correggere la bozza; non inventare un riferimento. |
| La scheda studenti contiene risposte | Non distribuirla. Chiedi di controllare il separatore, le immagini e il testo, poi esporta e ricontrolla. |
| Manca un’immagine nel PDF | Chiedi di verificare che sia un file locale nell’archivio e di rigenerare il PDF; se non disponibile, usa una versione testuale. |
| L’assistente segnala istruzioni non aggiornate | Chiedi di aggiornare i file dell’assistente nel vault e riprendi la richiesta. |
| Un documento approvato risulta cambiato | Non sovrascriverlo direttamente: chiedi una spiegazione, crea una bozza per la revisione e decidi tu se approvare la sostituzione. |

## Piccolo glossario

- **Vault / archivio:** la cartella che contiene il tuo lavoro.
- **Bozza:** materiale ancora da rivedere, in `3-Drafts`.
- **Documento approvato:** materiale che hai esplicitamente accettato, in `4-Approved`.
- **Fonte:** il materiale da cui proviene un’affermazione; una citazione aiuta a ritrovare il passaggio.
- **Punto di riferimento:** una versione salvata a cui puoi chiedere di tornare.
- **Esportazione:** il file Word o PDF preparato per essere condiviso o stampato, in `5-Exports`.
