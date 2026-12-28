import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

class ApiService {
  static const String base = 'http://127.0.0.1:8000/api';
  final sessionId = DateTime.now().millisecondsSinceEpoch.toString();

  Future<Map<String, dynamic>> send(
    String message, [
    List<String>? options,
  ]) async {
    final res = await http.post(
      Uri.parse('$base/chat/'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'session_id': sessionId,
        'message': message,
        if (options != null) 'options': options,
      }),
    );
    return jsonDecode(res.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> sendImage(
    Uint8List bytes,
    String filename,
  ) async {
    final req = http.MultipartRequest('POST', Uri.parse('$base/shop-image/'))
      ..fields['session_id'] = sessionId
      ..files.add(
        http.MultipartFile.fromBytes(
          'image',
          bytes,
          filename: filename.isNotEmpty ? filename : 'photo.jpg',
        ),
      );
    final res = await http.Response.fromStream(await req.send());
    return jsonDecode(res.body) as Map<String, dynamic>;
  }
}
