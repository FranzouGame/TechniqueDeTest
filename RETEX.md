# Retour d'expérience

## Bilan général

Mon retour sur ce projet est assez mitigé.

D'un côté, j'ai trouvé très intéressant d'aborder les tests avec cette démarche progressive :
d'abord un plan, puis des tests écrits avant l'implémentation (et donc tous en erreur), puis une
implémentation minimale qui les fait passer, et enfin la suite de tests complète. Cette méthode
oblige à réfléchir au comportement attendu avant d'écrire la moindre ligne de code.

D'un autre côté, le contexte actuel de l'IA change beaucoup la donne. Une grande partie du travail
demandé pourrait aujourd'hui être automatisée en un seul prompt. Personnellement, cela ne m'a pas
donné envie de m'y investir à 100 %, car l'exercice devient très redondant. J'aurais préféré des
tests plus simples et plus courts, mieux adaptés à ce qu'on attend réellement aujourd'hui dans le
monde des tests, où l'IA prend une place de plus en plus importante.

En dehors de cela, l'exercice m'a beaucoup plu. Le sujet reste néanmoins assez complexe à
comprendre, ce qui ne facilite pas la tâche, mais qui constitue un bon défi pour la conception des
tests.

## Ce que je pense avoir bien fait

- **Le plan de tests dès le départ.** J'ai pris le temps de réfléchir moi-même aux tests, aux cas
  limites et à la compréhension globale du sujet (le rôle de chaque composant, le format binaire,
  les échanges avec le PointSetManager) avant de commencer.
- **Le nommage des tests.** Les noms décrivent le comportement vérifié, ce qui rend les échecs
  faciles à comprendre sans lire le code du test.
- **La première phase de tests sans implémentation.** Le setup complet (fixtures, mock du
  PointSetManager, séparation des tests de performance, cibles `make`) était en place avant
  l'implémentation, ce qui a rendu la dernière phase beaucoup plus directe.
- **La lecture critique de la couverture.** J'avais anticipé, dès le deuxième rendu, que les 100 %
  de couverture affichés à ce moment-là ne voulaient rien dire : les fonctions levaient simplement
  `NotImplementedError`, et cette ligne suffisait à les marquer comme couvertes.

## Ce que j'ai moins bien fait

- **Je n'avais pas tout prévu.** Mon plan ne couvrait pas le comportement du vrai client HTTP qui
  interroge le PointSetManager. Il manquait donc une couche entière de tests, l'appel réseau réel,
  la connexion refusée, le délai dépassé et les tests de bout en bout. Le mock utilisé dans les
  tests d'API masquait complètement cette partie.
- **Les premiers points alignés.** Ce cas limite a posé un vrai problème lors de l'implémentation :
  l'algorithme a besoin d'un premier triangle non dégénéré, et si les premiers points triés sont
  alignés, il faut les traiter à part. Je ne l'avais pas identifié dans le plan, où je ne testais
  que le cas où *tous* les points sont alignés.

## Ce que j'ai appris

Je ne m'y attendais pas, mais les tests les plus utiles ont été ceux qui vérifient des
**propriétés** plutôt qu'un résultat exact : l'aire totale couverte par les triangles, la validité
des indices, l'absence de triangle d'aire nulle, et le critère de Delaunay. Ils fonctionnent sur des
ensembles de points dont on ne peut pas prévoir la triangulation à la main, et ils restent valables
quel que soit l'algorithme choisi.

## Ce que je ferais autrement

- Lister tous les composants traversés par une requête (y compris la couche réseau) avant d'écrire
  le plan, pour ne pas oublier de couche entière.
- Chercher les cas limites *partiels* (une partie des données dégénérée) et pas seulement les cas où
  toutes les données le sont.
- Privilégier plus tôt les tests de propriétés, complétés par quelques exemples précis.
