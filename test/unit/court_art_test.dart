import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:open_patience/core/card.dart';
import 'package:open_patience/presentation/court_art.dart';

void main() {
  test('each court card maps to the picture for its rank and colour', () {
    const Map<int, String> ranks = <int, String>{
      11: 'jack',
      12: 'queen',
      13: 'king',
    };
    for (final Suit suit in Suit.values) {
      ranks.forEach((int rank, String name) {
        final Card card = Card(suit: suit, rank: rank, faceUp: true);
        final String colour = card.isRed ? 'red' : 'black';
        expect(
          CourtArt.assetFor(card),
          'assets/images/cards/${name}_$colour.webp',
        );
      });
    }
  });

  test('ace to ten have no picture', () {
    for (final Suit suit in Suit.values) {
      for (int rank = aceRank; rank <= 10; rank++) {
        expect(CourtArt.assetFor(Card(suit: suit, rank: rank)), isNull);
      }
    }
  });

  test('all six pictures exist and their folder is bundled', () {
    expect(CourtArt.allAssets.toSet(), hasLength(6));
    for (final String asset in CourtArt.allAssets) {
      expect(File(asset).existsSync(), isTrue, reason: asset);
    }
    expect(
      File('pubspec.yaml').readAsStringSync(),
      contains('- assets/images/cards/'),
    );
  });
}
