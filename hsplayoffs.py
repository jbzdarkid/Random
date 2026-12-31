import aiohttp
import asyncio
import functools
import types
from pathlib import Path

import battlefy.tournament as bt
HEADERS = {
  'User-Agent': 'https://github.com/jbzdarkid/Random',
  'Origin': 'https://battlefy.com',
}
bt.aiohttp = types.SimpleNamespace(ClientSession=functools.partial(aiohttp.ClientSession, headers=HEADERS))

TOURNAMENTS = [
  '69a9fab94fe28b0012b4bf8d', '69a9fb1fef8cb400130adec4', '69a9fb9cef8cb400130adee1', # Winter
  '69fbb87078ae0900138585f9', '69fbb38078ae0900138585c9', '69fbb6e378ae0900138585eb', # Spring
  '6a428ed88a9628001313d3b0', '6a428cea3232ef0012e5f4bf', '6a4289c78a9628001313d372', # Summer
]
data = {}

for tournament_id in TOURNAMENTS:
  tournament = asyncio.run(bt.TournamentClient().get_tournament(tournament_id))
  parts = tournament.name.split(' ')
  season = parts[3]
  region = parts[-1]

  print('Fetched data for', region, season, 'found', len(tournament.teams), 'players')

  # HS tournaments are played in "teams" of 1 player each
  for player in tournament.teams:
    if player.name not in data:
      data[player.name] = {
        'region': region,
        'total_wins': 0,
      }

  swiss = [stage for stage in tournament.stages if stage.name.startswith('Swiss')][0]
  for standing in swiss.standings:
    player_name = standing.team.name
    data[player_name][season] = [standing.set_wins, standing.set_losses]
    data[player_name]['total_wins'] += standing.set_wins

  top8 = [stage for stage in tournament.stages if stage.name == 'Top 8'][0]
  for match in top8.raw_matches:
    if match['top']['winner']:
      winner = match['top']['team']['name']
      loser = match['bottom']['team']['name']
    elif match['bottom']['winner']:
      winner = match['bottom']['team']['name']
      loser = match['top']['team']['name']
    else:
      continue # The qualifiers only played the "first round" of the top 8 bracket, because the top 4 went to the championship.
    data[winner][season][0] += 1
    data[loser][season][1] += 1
    data[winner]['total_wins'] += 1

def sort_key(player_name):
  return (-data[player_name]['total_wins'], player_name)

sorted_players = sorted(data.keys(), key=sort_key)
for region in ['Americas', 'Europe', 'Asia']:
  with Path(f'out-{region}.tsv').open('w', encoding='utf-8') as f:
    row = ('Name', 'Winter', 'Spring', 'Summer', 'Total Wins')
    f.write('\t'.join(row) + '\n')
    for player_name in sorted_players:
      player = data[player_name]
      if player['region'] != region:
        continue
      winter = f'{player["Winter"][0]}-{player["Winter"][1]}' if 'Winter' in player else ''
      spring = f'{player["Spring"][0]}-{player["Spring"][1]}' if 'Spring' in player else ''
      summer = f'{player["Summer"][0]}-{player["Summer"][1]}' if 'Summer' in player else ''
      row = (player_name, winter, spring, summer, player['total_wins'])
      f.write('\t'.join(map(str, row)) + '\n')

with Path('out-combined.tsv').open('w', encoding='utf-8') as f:
  row = ('Name', 'Winter', 'Spring', 'Summer', 'Total Wins')
  f.write('\t'.join(row) + '\n')
  for player_name in sorted_players:
    player = data[player_name]
    winter = f'{player["Winter"][0]}-{player["Winter"][1]}' if 'Winter' in player else ''
    spring = f'{player["Spring"][0]}-{player["Spring"][1]}' if 'Spring' in player else ''
    summer = f'{player["Summer"][0]}-{player["Summer"][1]}' if 'Summer' in player else ''
    row = (player_name, winter, spring, summer, player['total_wins'])
    f.write('\t'.join(map(str, row)) + '\n')
