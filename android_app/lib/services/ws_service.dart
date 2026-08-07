import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

import 'api_service.dart';

class WsService extends ChangeNotifier {
  final ApiService apiService;
  WebSocketChannel? _channel;

  // Screen frame – latest JPEG bytes
  Uint8List? latestFrame;

  // Incoming messages (questions, status updates)
  final List<Map<String, dynamic>> messages = [];

  WsService({required this.apiService});

  void connect(String wsBaseUrl) {
    final token = apiService.token;
    if (token.isEmpty) return;
    final uri = Uri.parse('$wsBaseUrl/ws/client?token=$token');
    _channel = WebSocketChannel.connect(uri);
    _channel!.stream.listen(
      _onData,
      onDone: _onDone,
      onError: _onError,
    );
  }

  void _onData(dynamic data) {
    if (data is Uint8List) {
      latestFrame = data;
      notifyListeners();
      return;
    }
    try {
      final msg = jsonDecode(data as String) as Map<String, dynamic>;
      messages.add(msg);
      notifyListeners();
    } catch (_) {}
  }

  void _onDone() {
    _channel = null;
    notifyListeners();
  }

  void _onError(Object err) {
    debugPrint('WS error: $err');
  }

  void send(Map<String, dynamic> payload) {
    _channel?.sink.add(jsonEncode(payload));
  }

  /// Reply to an AI question
  void answerQuestion(String questionId, String text) {
    send({'type': 'answer', 'question_id': questionId, 'text': text});
  }

  /// Stop current task
  void stopTask() {
    send({'type': 'stop'});
  }

  @override
  void dispose() {
    _channel?.sink.close();
    super.dispose();
  }
}
