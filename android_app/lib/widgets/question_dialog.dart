import 'package:flutter/material.dart';

class QuestionDialog extends StatefulWidget {
  final String question;
  final void Function(String answer) onAnswer;

  const QuestionDialog({
    super.key,
    required this.question,
    required this.onAnswer,
  });

  @override
  State<QuestionDialog> createState() => _QuestionDialogState();
}

class _QuestionDialogState extends State<QuestionDialog> {
  final _ctrl = TextEditingController();

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  void _submit() {
    final answer = _ctrl.text.trim();
    if (answer.isEmpty) return;
    widget.onAnswer(answer);
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Row(
        children: [
          Icon(Icons.help_outline, color: Colors.orange),
          SizedBox(width: 8),
          Text('AI needs your help'),
        ],
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(widget.question),
          const SizedBox(height: 16),
          TextField(
            controller: _ctrl,
            decoration: const InputDecoration(
              hintText: 'Your answer…',
              border: OutlineInputBorder(),
            ),
            autofocus: true,
            onSubmitted: (_) => _submit(),
            maxLines: null,
          ),
        ],
      ),
      actions: [
        FilledButton(onPressed: _submit, child: const Text('Answer')),
      ],
    );
  }
}
