import 'dart:async';
// ignore: avoid_web_libraries_in_flutter
import 'dart:html' as html;
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:image_picker/image_picker.dart';
import 'package:speech_to_text/speech_to_text.dart';

import 'api_service.dart';
import 'main.dart';
import 'widgets.dart';

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key});

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final api = ApiService();
  final input = TextEditingController();
  final speech = SpeechToText();
  final tts = FlutterTts();

  final messages = <(String, bool)>[
    ('Hello! What would you like to eat today?', false),
  ];

  final extras = <int, Widget>{};
  StreamSubscription<html.ClipboardEvent>? _pasteSub;

  bool listening = false, loading = false, ready = false, sent = false;
  String _lastSentFull = '';
  String _lastHeard = '';
  List<String> _lastAlternates = [];

  @override
  void initState() {
    super.initState();
    tts.setLanguage('en-US');
    tts.setSpeechRate(0.45);

    _pasteSub = html.document.onPaste.listen((html.ClipboardEvent event) {
      final items = event.clipboardData?.items;
      if (items == null) return;
      for (var i = 0; i < (items.length ?? 0); i++) {
        final item = items[i];
        if (item.type != null && item.type!.startsWith('image/')) {
          event.preventDefault();
          final file = item.getAsFile();
          if (file == null) return;
          final reader = html.FileReader();
          reader.readAsArrayBuffer(file);
          reader.onLoadEnd.listen((_) {
            final result = reader.result;
            final filename = file.name.isNotEmpty ? file.name : 'pasted.png';
            if (result is Uint8List) {
              _uploadBytes(result, filename);
            } else if (result is ByteBuffer) {
              _uploadBytes(result.asUint8List(), filename);
            }
          });
          break;
        }
      }
    });
  }

  @override
  void dispose() {
    _pasteSub?.cancel();
    input.dispose();
    speech.cancel();
    tts.stop();
    super.dispose();
  }

  void add(String text, bool mine) {
    if (mounted) setState(() => messages.add((text, mine)));
  }

  Future<void> send(
    String text, {
    List<String>? options,
    bool speak = false,
  }) async {
    if (text.trim().isEmpty || loading) return;
    input.clear();
    add(text, true);
    final index = messages.length - 1;
    setState(() => loading = true);

    try {
      final data = await api.send(text, options);
      messages[index] = (data['heard'] ?? text, true);
      add(data['reply'], false);
      if (speak) {
        await tts.speak(
          (data['reply'] as String)
              .replaceAll('₹', 'rupees ')
              .replaceAll('•', ''),
        );
      }
    } catch (e) {
      add('Could not reach the server. Please try again.', false);
    }

    if (mounted) setState(() => loading = false);
  }

  String _onlyNewWords(String full) {
    final text = full.trim();
    if (_lastSentFull.isNotEmpty &&
        text.toLowerCase().startsWith(_lastSentFull.toLowerCase())) {
      return text.substring(_lastSentFull.length).trim();
    }
    return text;
  }

  void _submitVoice(String full, [List<String>? alts]) {
    if (sent) return;
    sent = true;
    final clean = _onlyNewWords(full);
    if (full.trim().isNotEmpty) {
      _lastSentFull = full.trim();
    }
    _lastHeard = '';
    _lastAlternates = [];
    speech.cancel();
    input.clear();
    if (mounted) setState(() => listening = false);
    if (clean.isNotEmpty) {
      send(clean, options: alts, speak: true);
    }
  }

  Future<void> listen() async {
    await tts.stop();
    if (listening) {
      await speech.stop();
      _submitVoice(_lastHeard, _lastAlternates);
      return;
    }

    if (!ready) {
      ready = await speech.initialize(
        onStatus: (s) {
          if (mounted) setState(() => listening = s == 'listening');
          if ((s == 'done' || s == 'notListening') &&
              !sent &&
              _lastHeard.trim().isNotEmpty) {
            _submitVoice(_lastHeard, _lastAlternates);
          }
        },
        onError: (e) {
          if (mounted) setState(() => listening = false);
          if (!sent && _lastHeard.trim().isNotEmpty) {
            _submitVoice(_lastHeard, _lastAlternates);
          } else {
            add(
              "Mic error (${e.errorMsg}). Check browser microphone permissions.",
              false,
            );
          }
        },
      );
    }

    if (!ready) return add('Allow microphone access to use voice.', false);

    sent = false;
    _lastHeard = '';
    _lastAlternates = [];
    input.clear();
    setState(() => listening = true);

    await speech.listen(
      listenFor: const Duration(seconds: 15),
      pauseFor: const Duration(seconds: 3),
      listenOptions: SpeechListenOptions(
        partialResults: true,
        cancelOnError: true,
      ),
      onResult: (r) {
        if (sent) return;
        _lastHeard = r.recognizedWords;
        _lastAlternates = r.alternates
            .map((a) => _onlyNewWords(a.recognizedWords))
            .where((w) => w.isNotEmpty)
            .toList();
        final fresh = _onlyNewWords(_lastHeard);
        setState(() {
          input.text = fresh;
        });
        if (r.finalResult && fresh.isNotEmpty) {
          _submitVoice(_lastHeard, _lastAlternates);
        }
      },
    );
  }

  Future<void> _uploadBytes(Uint8List bytes, String filename) async {
    if (loading || !mounted) return;
    extras[messages.length] = ClipRRect(
      borderRadius: BorderRadius.circular(16),
      child: Image.memory(bytes, height: 180, fit: BoxFit.cover),
    );
    add('Uploaded photo', true);
    setState(() => loading = true);

    try {
      final data = await api.sendImage(bytes, filename);
      if (data['shop'] != null) {
        extras[messages.length] = ShopCard(data['shop'], send);
      } else if (data['suggestions']?.isNotEmpty ?? false) {
        extras[messages.length] = Wrap(
          spacing: 8,
          children: [
            for (final name in data['suggestions'])
              ActionChip(
                label: Text(name),
                onPressed: () => send('show menu of $name'),
              ),
          ],
        );
      }
      add(data['reply'], false);
    } catch (e) {
      add('Could not check that photo. Please try again.', false);
    }

    if (mounted) setState(() => loading = false);
  }

  Future<void> pickImage(ImageSource source) async {
    if (loading) return;
    XFile? file;
    try {
      file = await ImagePicker().pickImage(
        source: source,
        preferredCameraDevice: CameraDevice.rear,
      );
    } catch (e) {
      return add('Could not open the camera or gallery: $e', false);
    }

    if (file == null || !mounted) return;
    final Uint8List bytes = await file.readAsBytes();
    await _uploadBytes(bytes, file.name);
  }

  Widget horizontalCard({
    required String title,
    required String subtitle,
    required String badge,
    required String action,
    required String command,
    required IconData icon,
  }) => Container(
    width: 210,
    margin: const EdgeInsets.only(right: 10),
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: Colors.grey.shade200),
      boxShadow: const [
        BoxShadow(
          color: Color(0x12000000),
          blurRadius: 6,
          offset: Offset(0, 2),
        ),
      ],
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          children: [
            Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: mint,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Icon(icon, size: 16, color: green),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                badge,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w600,
                  color: green,
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Text(
          title,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
        ),
        const SizedBox(height: 2),
        Text(
          subtitle,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(fontSize: 12, color: Colors.grey.shade700),
        ),
        const SizedBox(height: 10),
        SizedBox(
          width: double.infinity,
          height: 32,
          child: FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: green,
              padding: EdgeInsets.zero,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
              ),
            ),
            onPressed: () => send(command),
            child: Text(action, style: const TextStyle(fontSize: 12)),
          ),
        ),
      ],
    ),
  );

  Widget? _parseCard(String text) {
    final dish = RegExp(r'^• (.+): ₹(\d+) \((veg|non-veg)\), (.+)$')
        .firstMatch(text);
    if (dish != null) {
      return horizontalCard(
        title: dish[1]!,
        subtitle: dish[4]!,
        badge: '₹${dish[2]} • ${dish[3]}',
        action: 'Add to Cart',
        command: 'add 1 ${dish[1]} from ${dish[4]}',
        icon: Icons.restaurant_menu,
      );
    }

    final shop = RegExp(r'^• (.+), (.+) \((.+ km)\)$').firstMatch(text);
    if (shop != null) {
      return horizontalCard(
        title: shop[1]!,
        subtitle: shop[2]!,
        badge: shop[3]!,
        action: 'View Menu',
        command: 'show menu of ${shop[1]}',
        icon: Icons.storefront,
      );
    }

    return null;
  }

  List<Widget> _buildBotContent(String text) {
    final blocks = <Widget>[];
    final cardRow = <Widget>[];

    void flushCards() {
      if (cardRow.isEmpty) return;
      blocks.add(
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 6),
          child: SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(children: [...cardRow]),
          ),
        ),
      );
      cardRow.clear();
    }

    for (final rawLine in text.split('\n')) {
      final parsed = _parseCard(rawLine);
      if (parsed != null) {
        cardRow.add(parsed);
      } else {
        flushCards();
        if (rawLine.trim().isNotEmpty) {
          blocks.add(
            Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Text(rawLine),
            ),
          );
        }
      }
    }
    flushCards();
    return blocks;
  }

  Widget bubble((String, bool) message) {
    final (text, mine) = message;
    final hasCards =
        !mine && text.split('\n').any((l) => _parseCard(l) != null);

    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 5),
        padding: const EdgeInsets.all(12),
        constraints: BoxConstraints(
          maxWidth: hasCards ? MediaQuery.of(context).size.width * 0.88 : 330,
        ),
        decoration: BoxDecoration(
          color: mine ? green : mint,
          borderRadius: BorderRadius.circular(16),
        ),
        child: mine
            ? Text(text, style: const TextStyle(color: Colors.white))
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: _buildBotContent(text),
              ),
      ),
    );
  }

  Widget category(IconData icon, String label, String command) => Padding(
    padding: const EdgeInsets.only(right: 16),
    child: InkWell(
      onTap: () => send(command),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Icon(icon, color: green),
          ),
          const SizedBox(height: 4),
          Text(
            label,
            style: const TextStyle(color: Colors.white, fontSize: 12),
          ),
        ],
      ),
    ),
  );

  Widget header() => Container(
    width: double.infinity,
    padding: const EdgeInsets.fromLTRB(16, 12, 0, 14),
    decoration: const BoxDecoration(
      color: green,
      borderRadius: BorderRadius.vertical(bottom: Radius.circular(24)),
    ),
    child: SafeArea(
      bottom: false,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Danwa Assistant',
            style: TextStyle(
              color: Colors.white,
              fontSize: 24,
              fontWeight: FontWeight.bold,
            ),
          ),
          const Text(
            'Discover restaurants and dishes near you',
            style: TextStyle(color: Colors.white70),
          ),
          const SizedBox(height: 12),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                category(Icons.storefront, 'Nearby', 'find shops near me'),
                category(Icons.restaurant, 'Meals', 'find popular restaurants'),
                category(
                  Icons.ramen_dining,
                  'Asian',
                  'find chinese restaurants',
                ),
                category(Icons.local_cafe, 'Cafe', 'find cafe restaurants'),
                category(Icons.cake, 'Bakery', 'find bakery'),
                category(Icons.shopping_cart, 'Cart', 'show my cart'),
              ],
            ),
          ),
        ],
      ),
    ),
  );

  Widget inputBar() => Padding(
    padding: const EdgeInsets.all(12),
    child: Row(
      children: [
        IconButton(
          icon: const Icon(Icons.camera_alt, color: green),
          onPressed: () => pickImage(ImageSource.camera),
        ),
        IconButton(
          icon: const Icon(Icons.photo, color: green),
          onPressed: () => pickImage(ImageSource.gallery),
        ),
        Expanded(
          child: TextField(
            controller: input,
            textInputAction: TextInputAction.send,
            onSubmitted: (v) => send(v),
            decoration: InputDecoration(
              hintText: listening ? 'Listening...' : 'Type, speak, or paste...',
              filled: true,
              fillColor: Colors.grey.shade100,
              contentPadding: const EdgeInsets.symmetric(
                horizontal: 16,
                vertical: 10,
              ),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(24),
                borderSide: BorderSide.none,
              ),
            ),
          ),
        ),
        const SizedBox(width: 8),
        IconButton.filled(
          style: IconButton.styleFrom(
            backgroundColor: listening ? Colors.red : green,
          ),
          icon: Icon(listening ? Icons.stop : Icons.mic),
          onPressed: listen,
        ),
        const SizedBox(width: 4),
        IconButton.filled(
          style: IconButton.styleFrom(backgroundColor: green),
          icon: const Icon(Icons.send),
          onPressed: () => send(input.text),
        ),
      ],
    ),
  );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: Column(
        children: [
          header(),
          Expanded(
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: messages.length,
              itemBuilder: (context, index) {
                final msg = messages[index];
                final extra = extras[index];
                return Column(
                  crossAxisAlignment: msg.$2
                      ? CrossAxisAlignment.end
                      : CrossAxisAlignment.start,
                  children: [
                    if (extra != null) ...[extra, const SizedBox(height: 4)],
                    bubble(msg),
                  ],
                );
              },
            ),
          ),
          if (loading) const LinearProgressIndicator(),
          SafeArea(top: false, child: inputBar()),
        ],
      ),
    );
  }
}
