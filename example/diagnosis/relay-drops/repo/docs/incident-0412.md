# Missing readings, night of 12 April

- 02:00 to 02:05: the link came back and every sensor sent its stored backlog at once.
  Roughly 40 to 60 readings arrived in each flush interval.
- Nine readings never reached the archive. Three have been identified so far:
  A11 seq 2, A11 seq 3 and B21 seq 7. The other six are not identified yet.
- A1 and B2 were sending their own backlog in the same minutes (A1 seq 12 and 13,
  B2 seq 17 among them).
- A11 and B21 were the first sensors to reconnect.
- The relay logged no error, and its log for that night has since been rotated away.
  The gateway keeps its own arrival log for 14 days; the greenhouse operator can export it.
