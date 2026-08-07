import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_service.dart';
import '../services/ws_service.dart';
import '../widgets/question_dialog.dart';

class ChatScreen extends StatefulWidget {
  const ChatScreen({super.key});

  @override
  State<ChatScreen> createState() => _ChatScreenState();
}

class _ChatScreenState extends State<ChatScreen> {
  final _ctrl = TextEditingController();
  final _scroll = ScrollController();
  final _session = 'default';
  List<Map<String, dynamic>> _history = [];
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    _loadHistory();
    // Listen for AI questions coming via WebSocket
    context.read<WsService>().addListener(_onWsMessage);
  }

  @override
  void dispose() {
    _ctrl.dispose();
    _scroll.dispose();
    context.read<WsService>().removeListener(_onWsMessage);
    super.dispose();
  }

  void _onWsMessage() {
    final ws = context.read<WsService>();
    if (ws.messages.isEmpty) return;
    final last = ws.messages.last;
    if (last['type'] == 'question') {
      _showQuestionDialog(last);
    } else if (last['type'] == 'task_status') {
      final msg = 'Task ${last["task_id"]}: ${last["status"]}';
      setState(() {
        _history.add({'role': 'agent', 'content': msg, 'created': ''});
      });
      _scrollDown();
    }
  }

  void _showQuestionDialog(Map<String, dynamic> msg) {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => QuestionDialog(
        question: msg['text'] as String,
        onAnswer: (answer) {
          context
              .read<WsService>()
              .answerQuestion(msg['question_id'] as String, answer);
        },
      ),
    );
  }

  Future<void> _loadHistory() async {
    try {
      final h = await context.read<ApiService>().getChatHistory(_session);
      setState(() => _history = h);
      _scrollDown();
    } catch (_) {}
  }

  Future<void> _send() async {
    final text = _ctrl.text.trim();
    if (text.isEmpty) return;
    _ctrl.clear();
    setState(() {
      _history.add({'role': 'user', 'content': text, 'created': ''});
      _loading = true;
    });
    _scrollDown();
    try {
      final reply = await context.read<ApiService>().sendMessage(text, _session);
      setState(() {
        _history.add({'role': 'assistant', 'content': reply, 'created': ''});
      });
    } catch (e) {
      setState(() {
        _history.add({'role': 'assistant', 'content': 'Error: $e', 'created': ''});
      });
    } finally {
      setState(() => _loading = false);
      _scrollDown();
    }
  }

  void _scrollDown() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scroll.hasClients) {
        _scroll.animateTo(_scroll.position.maxScrollExtent,
            duration: const Duration(milliseconds: 200), curve: Curves.easeOut);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Expanded(
          child: ListView.builder(
            controller: _scroll,
            padding: const EdgeInsets.all(12),
            itemCount: _history.length,
            itemBuilder: (_, i) => _MessageBubble(msg: _history[i]),
          ),
        ),
        if (_loading) const LinearProgressIndicator(),
        _InputBar(ctrl: _ctrl, onSend: _send),
      ],
    );
  }
}

class _MessageBubble extends StatelessWidget {
  final Map<String, dynamic> msg;
  const _MessageBubble({required this.msg});

  @override
  Widget build(BuildContext context) {
    final role = msg['role'] as String;
    final isUser = role == 'user';
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 4),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        constraints:
            BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.75),
        decoration: BoxDecoration(
          color: isUser
              ? Theme.of(context).colorScheme.primaryContainer
              : role == 'agent'
                  ? Colors.orange.shade100
                  : Theme.of(context).colorScheme.surfaceContainerHighest,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Text(msg['content'] as String),
      ),
    );
  }
}

class _InputBar extends StatelessWidget {
  final TextEditingController ctrl;
  final VoidCallback onSend;
  const _InputBar({required this.ctrl, required this.onSend});

  @override
  Widget build(BuildContext context) {
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Row(
          children: [
            Expanded(
              child: TextField(
                controller: ctrl,
                decoration: const InputDecoration(
                  hintText: 'Message or command…',
                  border: OutlineInputBorder(),
                  isDense: true,
                ),
                onSubmitted: (_) => onSend(),
                maxLines: null,
              ),
            ),
            const SizedBox(width: 8),
            IconButton.filled(onPressed: onSend, icon: const Icon(Icons.send)),
          ],
        ),
      ),
    );
  }
}
