;; ===============================================
;; Code genere automatiquement par la chaine IDM
;; PIM (Ecore, metamodele_eau.py)
;;   -> M2M (transformation_m2m_netlogo.py)
;;   -> PSM (metamodele_agent.py)
;;   -> M2T (ce fichier)
;; ===============================================

globals [
  regle-distribution
  plafond-40L
  registre
  menages-servis-total
  menages-non-servis-total
  menages-sans-solution-total
  somme-temps-attente
  nb-satisfaits-total
  nombre-changements-borne-total
  nombre-abandons-total
  nombre-rationnements-total
  nombre-pannes-total
  nombre-remplissages-total
  volume-total-distribue
  menages-servis-ce-tick
  duree-journee-ticks
  nb-menages-prevus
  simulation-terminee
  nb-menages-uniques-servis-total
  poids-file-equite
  poids-distance-equite
]

breed [reservoirs reservoir]
breed [robinets robinet]
breed [gestionnaires gestionnaire]
breed [menages menage]
reservoirs-own [ niveau-actuel capacite-max seuil-critique id-point rationnement nombre-services volume-distribue ]
robinets-own [ etat debit reservoir-associe id-point ]
gestionnaires-own [ reservoir-surveille id-point ]
menages-own [ niveau-patience capacite-bidon point-eau-attache ticket-arrivee statut arrivee-programmee besoin-total besoin-restant compte-a-rebours nombre-visites ticks-service-restants deja-compte-aujourdhui ]

;; --- INITIALISATION ---
to setup
  clear-all

  set regle-distribution "FIFO"
  set plafond-40L 40
  set registre []
  set menages-servis-total 0
  set menages-non-servis-total 0
  set menages-sans-solution-total 0
  set somme-temps-attente 0
  set nb-satisfaits-total 0
  set nombre-changements-borne-total 0
  set nombre-abandons-total 0
  set nombre-rationnements-total 0
  set nombre-pannes-total 0
  set nombre-remplissages-total 0
  set volume-total-distribue 0
  set menages-servis-ce-tick 0
  set duree-journee-ticks 1440
  set nb-menages-prevus 0
  set simulation-terminee false
  set nb-menages-uniques-servis-total 0
  set poids-file-equite 15
  set poids-distance-equite 1.5

  ;; -- reservoirs (3 instance(s) du modele) --
  create-reservoirs 1 [
    set niveau-actuel 1500.0
    set capacite-max 1500.0
    set seuil-critique 200.0
    set id-point "A"
    set rationnement false
    set nombre-services 0
    set volume-distribue 0
    set shape "cylinder"
    set size 3
    set color scale-color blue niveau-actuel 0 capacite-max
    set label id-point
    set label-color black
  ]
  create-reservoirs 1 [
    set niveau-actuel 1500.0
    set capacite-max 1500.0
    set seuil-critique 200.0
    set id-point "B"
    set rationnement false
    set nombre-services 0
    set volume-distribue 0
    set shape "cylinder"
    set size 3
    set color scale-color blue niveau-actuel 0 capacite-max
    set label id-point
    set label-color black
  ]
  create-reservoirs 1 [
    set niveau-actuel 750.0
    set capacite-max 1500.0
    set seuil-critique 200.0
    set id-point "C"
    set rationnement false
    set nombre-services 0
    set volume-distribue 0
    set shape "cylinder"
    set size 3
    set color scale-color blue niveau-actuel 0 capacite-max
    set label id-point
    set label-color black
  ]
  layout-circle reservoirs 8

  ;; -- robinets (3 instance(s) du modele) --
  create-robinets 1 [
    set etat "ouvert"
    set debit 1
    set reservoir-associe "A"
    set id-point "A"
    set hidden? true
  ]
  create-robinets 1 [
    set etat "ouvert"
    set debit 1
    set reservoir-associe "B"
    set id-point "B"
    set hidden? true
  ]
  create-robinets 1 [
    set etat "ouvert"
    set debit 1
    set reservoir-associe "C"
    set id-point "C"
    set hidden? true
  ]

  ;; -- gestionnaires (3 instance(s) du modele) --
  create-gestionnaires 1 [
    set id-point "A"
    set hidden? true
  ]
  create-gestionnaires 1 [
    set id-point "B"
    set hidden? true
  ]
  create-gestionnaires 1 [
    set id-point "C"
    set hidden? true
  ]

  ;; -- menages (100 instance(s) du modele) --
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 606
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 662
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 26
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 739
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 108
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 23
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 129
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 743
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 166
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 707
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 150
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 1
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 261
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 687
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 55
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 352
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 97
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 88
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 611
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 737
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 96
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 75
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 496
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 365
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 780
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 169
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 74
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 299
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 374
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 162
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 263
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 53
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 779
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 511
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 162
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 62
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 97
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 163
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 656
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 614
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 8
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 385
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 54
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 470
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 341
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 127
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 164
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 667
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 143
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 749
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 749
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 56
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 250
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 623
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 236
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 40
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 396
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 698
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 119
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 741
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 185
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 629
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 737
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 573
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 628
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 40
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 667
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 570
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 27
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 332
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 439
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 639
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 41
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 735
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 486
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 4
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 92
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 593
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 14
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 145
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 223
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 617
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 452
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 245
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 740
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 135
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 396
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 456
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 533
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 79
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 171
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 712
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.7
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 411
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.8
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 57
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.9000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 5
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 1.0
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 658
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.3
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 601
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.4
    set capacite-bidon 20.0
    set point-eau-attache "B"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 161
    set besoin-total 30
    set besoin-restant 30
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.5
    set capacite-bidon 20.0
    set point-eau-attache "C"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 17
    set besoin-total 40
    set besoin-restant 40
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  create-menages 1 [
    set niveau-patience 0.6000000000000001
    set capacite-bidon 20.0
    set point-eau-attache "A"
    set ticket-arrivee 0
    set statut "pas arrive"
    set arrivee-programmee 349
    set besoin-total 20
    set besoin-restant 20
    set compte-a-rebours 0
    set nombre-visites 0
    set ticks-service-restants 0
    set deja-compte-aujourdhui false
    set shape "person"
    set color yellow
    set hidden? true
    let mon-point-natal point-eau-attache
    let reservoir-natal one-of reservoirs with [id-point = mon-point-natal]
    if reservoir-natal != nobody [ move-to reservoir-natal ]
  ]
  set nb-menages-prevus count menages

  reset-ticks
end

;; --- BOUCLE DE SIMULATION ---
to go

  ;; -- MC : "Fin de journee" -- des que la journee simulee est
  ;; terminee (duree ecoulee ou tous les menages prevus traites), on
  ;; calcule le bilan UNE SEULE FOIS (garde simulation-terminee) puis
  ;; on arrete la simulation.
  if journee-terminee? [
    if not simulation-terminee [
      finaliser-journee
    ]
    stop
  ]

  ;; remis a 0 CHAQUE tick (avant toute distribution) : alimente le plot
  ;; "menages servis par tick", contrairement a menages-servis-total qui
  ;; est cumulatif sur toute la journee
  set menages-servis-ce-tick 0

  ask gestionnaires [ surveiller-stock ]
  ask menages [ demander-eau ]
  foreach [id-point] of reservoirs [ pt -> gerer-file-fifo pt ]
  gerer-pannes-robinet
  jirama-remplir-reservoirs
  ask reservoirs [
    set color scale-color blue niveau-actuel 0 capacite-max
    set size (1 + 2 * (niveau-actuel / capacite-max))
    set label (word id-point " " (round niveau-actuel) "L")
  ]
  ask robinets with [etat = "panne"] [
    let mon-reservoir reservoir-associe
    ask reservoirs with [id-point = mon-reservoir] [ set color gray ]
  ]
  tick
end

;; --- PROCEDURES ET COMPORTEMENTS ---
to-report do-prelever [quantite]
  let effective min (list quantite niveau-actuel)
  set niveau-actuel niveau-actuel - effective
  report effective
end

to surveiller-stock
  ;; MC : "Gestionnaire observe le stock -> Stock faible ? -> rationnement
  ;; automatique". Chaque gestionnaire ne surveille que son propre point
  ;; d'eau (meme id-point que son reservoir associe).
  let mon-reservoir one-of reservoirs with [id-point = [id-point] of myself]
  if mon-reservoir != nobody [
    let etait-critique [rationnement] of mon-reservoir
    let est-critique ([niveau-actuel] of mon-reservoir <= [seuil-critique] of mon-reservoir)
    ask mon-reservoir [ set rationnement est-critique ]
    ;; notification emise UNE FOIS, au moment ou le stock bascule sous le
    ;; seuil critique (pas a chaque tick tant qu'il y reste) : c'est le
    ;; gestionnaire qui donne l'alerte, pas le reservoir lui-meme.
    if est-critique and not etait-critique [
      print (word "[ALERTE gestionnaire] Stock faible au point " ([id-point] of mon-reservoir)
        " -- niveau " (precision ([niveau-actuel] of mon-reservoir) 1) "L / seuil "
        ([seuil-critique] of mon-reservoir) "L -- rationnement active (tick " ticks ")")
      set registre lput (list ticks "alerte-stock-faible" ([id-point] of mon-reservoir)
        ([niveau-actuel] of mon-reservoir)) registre
    ]
  ]
end

to-report meilleur-point-avec-eau
  ;; Choix EQUITABLE, pas seulement "le plus proche" : parmi les points
  ;; non-vides avec robinet ouvert, on privilegie celui qui a le plus de
  ;; marge de stock au-dessus de son seuil critique et la file la plus
  ;; courte -- la distance ne reste qu'un critere secondaire (poids-distance-
  ;; equite). Objectif : que la demande se reequilibre spontanement entre les
  ;; 3 bornes plutot que de laisser les menages s'entasser sur "leur" point
  ;; d'origine pendant que les autres bornes restent sous-utilisees (cf bilan
  ;; ou C se vidait completement pendant que A/B gardaient un large surplus).
  let candidats reservoirs with [
    (niveau-actuel > 0) and
    (any? robinets with [(reservoir-associe = [id-point] of myself) and (etat = "ouvert")])
  ]
  ifelse any? candidats [
    report [id-point] of max-one-of candidats [
      (niveau-actuel - seuil-critique)
      - (poids-file-equite * (count menages with [
           (point-eau-attache = [id-point] of myself) and (statut = "en attente")
         ]))
      - (poids-distance-equite * (distance myself))
    ]
  ] [
    report "aucun"
  ]
end

to demander-eau
  if statut = "pas arrive" [
    if ticks >= arrivee-programmee [
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        ;; aucun reservoir n'a d'eau nulle part : marque non servi, retentera
        ;; plus tard (le lendemain simule) plutot que de rester bloque
        set statut "pas arrive"
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set statut "en approche"
        set hidden? false
        set color yellow
        let cible one-of reservoirs with [id-point = meilleur]
        if cible != nobody [
          move-to cible
          set heading random 360
          fd 12 + random 6  ;; apparait au loin, pour qu'on le voie approcher ensuite
        ]
      ]
    ]
    stop
  ]
  if statut = "en approche" [
    let mon-point point-eau-attache
    let cible one-of reservoirs with [id-point = mon-point]
    ifelse (cible = nobody) or ([niveau-actuel] of cible <= 0) [
      ;; le point vise s'est vide pendant qu'on marchait vers lui -> on
      ;; cherche ailleurs immediatement, pas la peine de continuer a marcher
      ;; vers un point a sec
      let ancien-point point-eau-attache
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        set statut "pas arrive"
        set hidden? true
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set nombre-changements-borne-total nombre-changements-borne-total + 1
        set registre lput (list ticks "changement-borne" who ancien-point meilleur) registre
      ]
    ] [
      face cible
      ifelse distance cible > 3 [
        fd 1  ;; se rapproche pas a pas, visible sur plusieurs ticks
      ] [
        set statut "en attente"
        set ticket-arrivee ticks
      ]
    ]
    stop
  ]
  if statut = "en attente" [
    let mon-point point-eau-attache
    let mon-reservoir one-of reservoirs with [id-point = mon-point]
    ifelse (mon-reservoir != nobody) and ([niveau-actuel] of mon-reservoir <= 0) [
      ;; le reservoir attendu vient de se vider : depart immediat vers le
      ;; point non-vide le plus proche, pas la peine d'attendre en vain
      let ancien-point point-eau-attache
      let meilleur meilleur-point-avec-eau
      ifelse meilleur = "aucun" [
        set statut "pas arrive"
        set hidden? true
        set menages-sans-solution-total menages-sans-solution-total + 1
        set arrivee-programmee ticks + 300 + random 300
      ] [
        set point-eau-attache meilleur
        set statut "en approche"
        set color orange
        set nombre-changements-borne-total nombre-changements-borne-total + 1
        set registre lput (list ticks "changement-borne" who ancien-point meilleur) registre
      ]
    ] [
      ;; le point a encore de l'eau, juste une file longue : abandon classique
      ;; par impatience si l'attente devient trop longue
      set niveau-patience niveau-patience - 0.001
      if niveau-patience <= 0 [
        ;; MC : "Menage trop impatient ? -> change de borne" -- mais un
        ;; menage a bout de patience ne se redirige pas systematiquement :
        ;; une partie (30%) abandonne purement et simplement pour la
        ;; journee, plutot que d'essayer une autre borne.
        ifelse random-float 1.0 < 0.3 [
          set statut "pas arrive"
          set hidden? true
          set color yellow
          set nombre-abandons-total nombre-abandons-total + 1
          set registre lput (list ticks "abandon" who point-eau-attache) registre
          set arrivee-programmee ticks + 300 + random 300
        ] [
          let ancien-point point-eau-attache
          let meilleur meilleur-point-avec-eau
          ifelse meilleur = "aucun" [
            set statut "pas arrive"
            set hidden? true
            set menages-sans-solution-total menages-sans-solution-total + 1
            set arrivee-programmee ticks + 300 + random 300
          ] [
            set point-eau-attache meilleur
            set statut "en approche"
            set color orange  ;; retour visuel : ce menage a du se rediriger
            set niveau-patience 0.5
            set menages-non-servis-total menages-non-servis-total + 1
            set nombre-changements-borne-total nombre-changements-borne-total + 1
            set registre lput (list ticks "changement-borne" who ancien-point meilleur) registre
          ]
        ]
      ]
    ]
  ]
  if statut = "en service" [
    ;; en train d'etre servi au robinet (remplissage progressif selon le
    ;; debit du robinet, cf gerer-file-fifo) -- le menage reste immobile ici
    ;; et "occupe" le robinet pendant ce temps, ce qui bloque les suivants
    ;; dans la file et fait donc apparaitre une vraie duree d'attente.
    set ticks-service-restants ticks-service-restants - 1
    if ticks-service-restants <= 0 [
      set statut "reparti"
      set compte-a-rebours 5
      set heading (heading + 180)  ;; repart en sens inverse du point d'eau
    ]
  ]
  if statut = "reparti" [
    ;; s'eloigne visiblement du point d'eau avant de disparaitre -- sans ca,
    ;; le passage vert/rouge -> invisible se faisait dans le meme tick que le
    ;; service, donc jamais vu a l'ecran
    fd 1
    set compte-a-rebours compte-a-rebours - 1
    if compte-a-rebours <= 0 [
      set statut "pas arrive"
      set hidden? true
    ]
  ]
end

to gerer-file-fifo [point]
  let r one-of reservoirs with [id-point = point]
  if r = nobody [ stop ]

  let file menages with [point-eau-attache = point and statut = "en attente"]

  ;; -- positionnement visuel de la file, ordonnee par ticket-arrivee (FIFO
  ;; visible = FIFO reel), execute a chaque tick meme si personne n'est servi
  let dir-sortante atan ([xcor] of r) ([ycor] of r)
  let file-triee sort-by [ [m1 m2] -> (([ticket-arrivee] of m1) < ([ticket-arrivee] of m2)) ] file
  let rang 0
  foreach file-triee [ m ->
    ask m [
      set heading dir-sortante
      move-to r
      fd 2 + rang * 1.2
    ]
    set rang rang + 1
  ]

  let rb one-of robinets with [reservoir-associe = point and etat = "ouvert"]

  ;; Un seul menage est servi A LA FOIS par robinet (statut "en service") :
  ;; s'il y en a deja un, on ne sert personne de plus ce tick -- c'est ca qui
  ;; cree une vraie file d'attente au lieu de vider toute la file en un tick.
  let deja-en-service any? menages with [point-eau-attache = point and statut = "en service"]

  if (rb != nobody) and (([niveau-actuel] of r) > 0) and (not deja-en-service) [
    if any? file [
      let premier min-one-of file [ticket-arrivee]
      let besoin-premier [besoin-restant] of premier
      ;; MC : "Stock faible ? -> rationnement automatique" -- si le
      ;; gestionnaire a detecte un niveau sous le seuil critique
      ;; (surveiller-stock), le plafond par passage est reduit de moitie
      ;; pour faire durer le reservoir plus longtemps.
      let plafond-effectif ifelse-value ([rationnement] of r) [ plafond-40L / 2 ] [ plafond-40L ]
      if [rationnement] of r [
        set nombre-rationnements-total nombre-rationnements-total + 1
      ]
      ;; borne par 3 facteurs : la capacite physique du bidon, le plafond
      ;; (normal ou reduit par rationnement), et ce qu'il lui reste
      ;; reellement a obtenir
      let quantite-demandee min (list ([capacite-bidon] of premier) plafond-effectif besoin-premier)
      let servi 0
      ask r [ set servi do-prelever quantite-demandee ]
      set menages-servis-total menages-servis-total + 1
      set menages-servis-ce-tick menages-servis-ce-tick + 1
      set volume-total-distribue volume-total-distribue + servi
      set somme-temps-attente somme-temps-attente + (ticks - [ticket-arrivee] of premier)
      set registre lput (list ticks "distribution" point servi ([who] of premier)) registre
      ask r [
        set nombre-services nombre-services + 1
        set volume-distribue volume-distribue + servi
      ]

      ask premier [
        set besoin-restant besoin-restant - servi
        set nombre-visites nombre-visites + 1
        ifelse nombre-visites >= 2 [
          ;; deja venu au moins une fois avant : rouge, qu'il soit satisfait
          ;; cette fois-ci ou non (BUG CORRIGE : avant, le rouge dependait du
          ;; plafond de 40L atteint en un seul passage -- or le bidon (20L)
          ;; est plus restrictif que le plafond et le declenchait des le tout
          ;; premier passage, jamais un vrai "2eme passage")
          set color red
        ] [
          set color green
        ]
        ifelse besoin-restant <= 0 [
          ;; besoin comble : revient longtemps apres (jour suivant), avec un
          ;; nouveau besoin plein -- sinon un menage satisfait une fois ne
          ;; redemanderait plus jamais d'eau de toute la simulation
          set besoin-restant besoin-total
          set arrivee-programmee ticks + 300 + random 300
          set nb-satisfaits-total nb-satisfaits-total + 1
          ;; couverture REELLE (menages distincts, pas evenements) : cf
          ;; nb-menages-uniques-servis-total plus haut
          if not deja-compte-aujourdhui [
            set nb-menages-uniques-servis-total nb-menages-uniques-servis-total + 1
            set deja-compte-aujourdhui true
          ]
        ] [
          ;; pas encore comble : revient vite dans la journee pour le reste
          ;; (cf MC 4.4 "tentative de second passage")
          set arrivee-programmee ticks + 30 + random 30
        ]
        ;; BUG CORRIGE (temps d'attente) : le menage repartait AUSSITOT servi
        ;; (statut "reparti" en un seul tick), donc le robinet etait libere
        ;; immediatement et le suivant en file servi le meme tick -- avec
        ;; ~100 menages et 1440 ticks, quasi personne n'attendait jamais.
        ;; Desormais il "occupe" le robinet pendant un temps proportionnel au
        ;; volume servi et au debit reel du robinet (1 tick par litre/debit),
        ;; ce qui fait s'accumuler une vraie file aux heures de pointe.
        set statut "en service"
        set ticks-service-restants (max (list 1 (ceiling (servi / [debit] of rb))))
      ]
    ]
  ]
end

to gerer-pannes-robinet
  ask robinets [
    if etat = "ouvert" [
      if random 10000 < 2 [
        set etat "panne"
        set nombre-pannes-total nombre-pannes-total + 1
        set registre lput (list ticks "panne" id-point) registre
      ]
    ]
    if etat = "panne" [
      if random 100 < 5 [
        set etat "ouvert"
        set registre lput (list ticks "reparation" id-point) registre
      ]
    ]
  ]
end

to jirama-remplir-reservoirs
  ask reservoirs [
    if ((remainder ticks 1440) = 0) and (ticks > 0) [
      let alea random 100
      ifelse alea < 70 [
        ;; livraison normale
        set niveau-actuel capacite-max
        set nombre-remplissages-total nombre-remplissages-total + 1
        set registre lput (list ticks "remplissage" id-point "normal") registre
      ] [
        ifelse alea < 90 [
          ;; retard de livraison : remplissage partiel seulement (cf scenario 3.2 du MC)
          set niveau-actuel min (list capacite-max (niveau-actuel + capacite-max * 0.5))
          set nombre-remplissages-total nombre-remplissages-total + 1
          set registre lput (list ticks "remplissage" id-point "partiel") registre
        ] [
          ;; panne totale de livraison : aucun remplissage ce jour -- le
          ;; retour a la normale se joue tout seul au tirage du jour suivant
          set niveau-actuel niveau-actuel
          set registre lput (list ticks "remplissage" id-point "aucun") registre
        ]
      ]
    ]
  ]
end

to-report temps-attente-moyen
  ifelse menages-servis-total > 0 [
    report somme-temps-attente / menages-servis-total
  ] [
    report 0
  ]
end

to-report taux-satisfaction
  ;; part des services qui ont comble le besoin du menage du premier coup
  ifelse menages-servis-total > 0 [
    report (nb-satisfaits-total / menages-servis-total) * 100
  ] [
    report 0
  ]
end

to-report taux-utilisation-borne [point]
  ;; part du volume total distribue qui est passee par ce point d'eau --
  ;; sert a reperer un point sur- ou sous-utilise par rapport aux autres
  let r one-of reservoirs with [id-point = point]
  if r = nobody [ report 0 ]
  ifelse volume-total-distribue > 0 [
    report ([volume-distribue] of r / volume-total-distribue) * 100
  ] [
    report 0
  ]
end

to-report equite-ecart-utilisation
  ;; indicateur d'equite simple : ecart entre le point le plus sollicite et
  ;; le moins sollicite (en % du volume total distribue). Plus il est proche
  ;; de 0, plus la charge est repartie equitablement entre les 3 bornes ;
  ;; un ecart eleve signale qu'une borne est sur-utilisee pendant que
  ;; d'autres restent sous-utilisees.
  ifelse volume-total-distribue > 0 [
    let taux [taux-utilisation-borne id-point] of reservoirs
    report (max taux) - (min taux)
  ] [
    report 0
  ]
end

to-report longueur-file [point]
  ;; nombre de menages actuellement "en attente" a ce point -- alimente le
  ;; plot "longueur des files d'attente"
  report count menages with [point-eau-attache = point and statut = "en attente"]
end

to afficher-statistiques
  print (word "Ticks ecoules : " ticks)
  print (word "Menages servis (evenements) : " menages-servis-total)
  print (word "Jamais servis (aucun point disponible) : " menages-sans-solution-total)
  print (word "Redirections par impatience : " menages-non-servis-total)
  print (word "Changements de borne (total) : " nombre-changements-borne-total)
  print (word "Abandons : " nombre-abandons-total)
  print (word "Distributions sous rationnement : " nombre-rationnements-total)
  print (word "Pannes robinet : " nombre-pannes-total)
  print (word "Remplissages JIRAMA : " nombre-remplissages-total)
  print (word "Volume total distribue (L) : " volume-total-distribue)
  print (word "Temps d'attente moyen (ticks) : " temps-attente-moyen)
  print (word "Taux de satisfaction (%) : " taux-satisfaction)
end

to-report journee-terminee?
  ;; fin de journee des que la duree simulee est ecoulee, OU des que tous les
  ;; menages prevus ont ete servis au moins une fois -- le premier des deux
  ;; criteres qui survient (cf MC : "Fin de journee").
  ;; BUG CORRIGE (equite/couverture) : la condition comparait auparavant
  ;; menages-servis-total (un compteur d'EVENEMENTS, incremente aussi pour un
  ;; 2e passage du meme menage) a nb-menages-prevus (un nombre de MENAGES).
  ;; Un jour pouvait donc se terminer avec "100% servis" affiche alors que
  ;; certains menages n'avaient jamais ete servis, masques par d'autres
  ;; comptes deux fois. On utilise desormais nb-menages-uniques-servis-total,
  ;; qui ne compte chaque menage qu'une seule fois par jour simule.
  ifelse (ticks >= duree-journee-ticks) or
         ((nb-menages-prevus > 0) and (nb-menages-uniques-servis-total >= nb-menages-prevus)) [
    report true
  ] [
    report false
  ]
end

to finaliser-journee
  ;; declenchee une seule fois (garde simulation-terminee) par go(), voir
  ;; generate_netlogo_code.py : evite de recalculer/reimprimer le bilan a
  ;; chaque tick une fois la journee terminee
  set simulation-terminee true
  afficher-bilan-journee
end

to afficher-bilan-journee
  print "=========================================="
  print "BILAN DE FIN DE JOURNEE"
  print "=========================================="
  print (word "Ticks ecoules : " ticks "/" duree-journee-ticks)
  ifelse nb-menages-prevus > 0 [
    ;; nb-menages-uniques-servis-total (menages DISTINCTS), plus fiable que
    ;; menages-servis-total (evenements) pour juger la couverture reelle --
    ;; les deux sont affiches pour que l'ecart entre les deux soit visible.
    print (word "Menages servis (distincts) : " nb-menages-uniques-servis-total "/" nb-menages-prevus
      " (" (precision ((nb-menages-uniques-servis-total / nb-menages-prevus) * 100) 1) "%)")
    print (word "  dont evenements de service (visites + 2e passages) : " menages-servis-total)
  ] [
    print "Menages servis : n/d (aucun menage prevu)"
  ]
  print (word "Temps d'attente moyen (ticks) : " (precision temps-attente-moyen 1))
  print (word "Taux de satisfaction (%) : " (precision taux-satisfaction 1))
  print (word "Volume total distribue (L) : " (precision volume-total-distribue 1))
  print (word "Distributions sous rationnement : " nombre-rationnements-total)
  print (word "Pannes robinet : " nombre-pannes-total)
  print (word "Changements de borne (redirections) : " nombre-changements-borne-total)
  print (word "Abandons : " nombre-abandons-total)
  print (word "Remplissages JIRAMA : " nombre-remplissages-total)
  print (word "Ecart d'utilisation entre bornes (max - min, indicateur d'equite, %) : "
    (precision equite-ecart-utilisation 1))
  print "Detail par point d'eau :"
  ask reservoirs [
    print (word "  Point " id-point " : " (precision niveau-actuel 1) " / " capacite-max
      " L restants -- " nombre-services " distribution(s) ; " volume-distribue
      " L servis ; taux d'utilisation " (precision (taux-utilisation-borne id-point) 1) "%"
      (ifelse-value rationnement [" [rationnement actif]"] [""]))
  ]
end

@#$#$#$#$
GRAPHICS-WINDOW
210
10
647
448
-1
-1
13.0
1
10
1
1
1
0
1
1
1
-16
16
-16
16
0
0
1
ticks
30.0

BUTTON
10
10
100
43
NIL
setup
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
10
48
100
81
NIL
go
T
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

MONITOR
10
90
190
135
Temps attente moyen (ticks)
temps-attente-moyen
1
1
11

MONITOR
10
140
190
185
Taux de satisfaction (%)
taux-satisfaction
1
1
11

MONITOR
10
190
190
235
Volume total distribue (L)
volume-total-distribue
0
1
11

MONITOR
10
240
190
285
Distributions sous rationnement
nombre-rationnements-total
0
1
11

MONITOR
10
290
190
335
Pannes robinet
nombre-pannes-total
0
1
11

MONITOR
10
340
190
385
Abandons
nombre-abandons-total
0
1
11

MONITOR
10
390
190
435
Remplissages JIRAMA
nombre-remplissages-total
0
1
11

PLOT
205
460
555
660
Niveau des reservoirs
ticks
litres
0.0
10.0
0.0
10.0
true
true
"" ""
PENS
"A" 1.0 0 -13345367 true "" "plot [niveau-actuel] of one-of reservoirs with [id-point = "A"]"
"B" 1.0 0 -2674135 true "" "plot [niveau-actuel] of one-of reservoirs with [id-point = "B"]"
"C" 1.0 0 -10899396 true "" "plot [niveau-actuel] of one-of reservoirs with [id-point = "C"]"

PLOT
560
460
910
660
Longueur des files d'attente
ticks
menages en attente
0.0
10.0
0.0
10.0
true
true
"" ""
PENS
"A" 1.0 0 -13345367 true "" "plot longueur-file "A""
"B" 1.0 0 -2674135 true "" "plot longueur-file "B""
"C" 1.0 0 -10899396 true "" "plot longueur-file "C""

PLOT
915
460
1200
660
Menages servis par tick
ticks
menages
0.0
10.0
0.0
10.0
true
true
"" ""
PENS
"servis" 1.0 0 -13840069 true "" "plot menages-servis-ce-tick"
@#$#$#$#$

@#$#$#$#$

@#$#$#$#$
NetLogo 6.4.0
@#$#$#$#$

@#$#$#$#$

@#$#$#$#$

@#$#$#$#$

@#$#$#$#$

@#$#$#$#$
0
@#$#$#$#$
0