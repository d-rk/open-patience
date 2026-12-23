import 'package:flutter/material.dart' hide Card;
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:open_patience/core/card.dart';
import 'package:open_patience/presentation/card_view.dart';

/// A bundle in which every asset is missing.
class _EmptyBundle extends CachingAssetBundle {
  @override
  Future<ByteData> load(String key) async =>
      throw FlutterError('missing asset: $key');
}

Future<void> _pumpFace(
  WidgetTester tester,
  Card card, {
  Size size = const Size(60, 84),
  AssetBundle? bundle,
}) async {
  await tester.pumpWidget(
    DefaultAssetBundle(
      bundle: bundle ?? rootBundle,
      child: MaterialApp(
        home: Scaffold(
          body: Center(
            child: CardFace(card: card, size: size),
          ),
        ),
      ),
    ),
  );
}

Finder _picture(String asset) => find.byWidgetPredicate(
  (Widget w) =>
      w is Image &&
      w.image is AssetImage &&
      (w.image as AssetImage).assetName == asset,
);

void main() {
  const Card kingOfSpades = Card(suit: Suit.spades, rank: 13, faceUp: true);

  testWidgets('a face-up court shows its picture instead of the centre suit', (
    WidgetTester tester,
  ) async {
    await _pumpFace(tester, kingOfSpades);

    expect(_picture('assets/images/cards/king_black.webp'), findsOneWidget);
    expect(find.text('♠'), findsNWidgets(2));
    expect(find.text('K'), findsNWidgets(2));
  });

  testWidgets('a number card keeps its centre suit and has no picture', (
    WidgetTester tester,
  ) async {
    await _pumpFace(
      tester,
      const Card(suit: Suit.hearts, rank: 7, faceUp: true),
    );

    expect(find.byType(Image), findsNothing);
    expect(find.text('♥'), findsNWidgets(3));
  });

  testWidgets('a face-down court gives nothing away', (
    WidgetTester tester,
  ) async {
    await _pumpFace(tester, const Card(suit: Suit.diamonds, rank: 12));

    expect(find.byType(Image), findsNothing);
  });

  testWidgets('the picture adds nothing for screen readers', (
    WidgetTester tester,
  ) async {
    await _pumpFace(tester, kingOfSpades);

    // The corner texts merge into the card's label, as on every face-up card.
    expect(
      tester.getSemantics(find.byType(CardFace)),
      isSemantics(label: 'king of spades\nK\n♠\nK\n♠', isImage: false),
    );
  });

  testWidgets('a missing picture leaves a readable card', (
    WidgetTester tester,
  ) async {
    await _pumpFace(
      tester,
      const Card(suit: Suit.clubs, rank: 11, faceUp: true),
      bundle: _EmptyBundle(),
    );
    expect(find.byType(Image), findsOneWidget);

    await tester.runAsync(
      () => Future<void>.delayed(const Duration(milliseconds: 50)),
    );
    await tester.pump();

    expect(tester.takeException(), isNull);
    expect(find.byType(ErrorWidget), findsNothing);
    expect(find.text('J'), findsNWidgets(2));
  });

  testWidgets('a court fits the smallest card size', (
    WidgetTester tester,
  ) async {
    await _pumpFace(
      tester,
      const Card(suit: Suit.hearts, rank: 12, faceUp: true),
      size: const Size(24, 33.6),
    );

    expect(tester.takeException(), isNull);
  });
}
