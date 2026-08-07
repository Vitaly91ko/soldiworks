import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiService extends ChangeNotifier {
  String _token;
  String baseUrl;

  ApiService(this._token,
      {this.baseUrl = 'http://10.0.2.2:8000'}); // default: Android emulator → localhost

  String get token => _token;
  bool get isAuthenticated => _token.isNotEmpty;

  Map<String, String> get _headers {
    const bearer = 'Bearer ';
    return {
      'Content-Type': 'application/json',
      if (_token.isNotEmpty) 'Authorization': bearer + _token,
    };
  }

  Future<void> login(String username, String password) async {
    final resp = await http.post(
      Uri.parse('$baseUrl/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username, 'password': password}),
    );
    if (resp.statusCode == 200) {
      final data = jsonDecode(resp.body) as Map<String, dynamic>;
      _token = data['access_token'] as String;
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('token', _token);
      notifyListeners();
    } else {
      throw Exception('Login failed: ${resp.body}');
    }
  }

  Future<void> logout() async {
    _token = '';
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('token');
    notifyListeners();
  }

  Future<List<Map<String, dynamic>>> getChatHistory(String session) async {
    final resp = await http.get(
      Uri.parse('$baseUrl/chat/history?session=$session'),
      headers: _headers,
    );
    _checkStatus(resp);
    return List<Map<String, dynamic>>.from(jsonDecode(resp.body) as List);
  }

  Future<String> sendMessage(String message, String session) async {
    final resp = await http.post(
      Uri.parse('$baseUrl/chat/send'),
      headers: _headers,
      body: jsonEncode({'message': message, 'session': session}),
    );
    _checkStatus(resp);
    final data = jsonDecode(resp.body) as Map<String, dynamic>;
    return data['reply'] as String;
  }

  Future<Map<String, dynamic>> createTask(
      String action, Map<String, dynamic> params) async {
    final resp = await http.post(
      Uri.parse('$baseUrl/tasks/create'),
      headers: _headers,
      body: jsonEncode({'action': action, 'params': params}),
    );
    _checkStatus(resp);
    return jsonDecode(resp.body) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> listTasks() async {
    final resp = await http.get(
      Uri.parse('$baseUrl/tasks/list'),
      headers: _headers,
    );
    _checkStatus(resp);
    return List<Map<String, dynamic>>.from(jsonDecode(resp.body) as List);
  }

  Future<void> teachLesson(Map<String, dynamic> content, List<String> tags) async {
    final resp = await http.post(
      Uri.parse('$baseUrl/chat/teach'),
      headers: _headers,
      body: jsonEncode({'content': content, 'tags': tags}),
    );
    _checkStatus(resp);
  }

  void _checkStatus(http.Response resp) {
    if (resp.statusCode >= 400) {
      throw Exception('API error ${resp.statusCode}: ${resp.body}');
    }
  }
}
