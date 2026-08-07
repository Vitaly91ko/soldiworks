import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_service.dart';

class TasksScreen extends StatefulWidget {
  const TasksScreen({super.key});

  @override
  State<TasksScreen> createState() => _TasksScreenState();
}

class _TasksScreenState extends State<TasksScreen> {
  List<Map<String, dynamic>> _tasks = [];
  bool _loading = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      _tasks = await context.read<ApiService>().listTasks();
    } catch (_) {}
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _newTask() async {
    final result = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => const _NewTaskDialog(),
    );
    if (result != null) {
      try {
        await context
            .read<ApiService>()
            .createTask(result['action'] as String, result['params'] as Map<String, dynamic>);
        _load();
      } catch (e) {
        if (mounted) {
          ScaffoldMessenger.of(context)
              .showSnackBar(SnackBar(content: Text('Error: $e')));
        }
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(
              onRefresh: _load,
              child: _tasks.isEmpty
                  ? const Center(child: Text('No tasks yet.'))
                  : ListView.builder(
                      itemCount: _tasks.length,
                      itemBuilder: (_, i) => _TaskTile(task: _tasks[i]),
                    ),
            ),
      floatingActionButton: FloatingActionButton(
        onPressed: _newTask,
        child: const Icon(Icons.add),
      ),
    );
  }
}

class _TaskTile extends StatelessWidget {
  final Map<String, dynamic> task;
  const _TaskTile({required this.task});

  Color _statusColor(String s) => switch (s) {
        'done' => Colors.green,
        'error' => Colors.red,
        'running' => Colors.orange,
        _ => Colors.grey,
      };

  @override
  Widget build(BuildContext context) {
    final status = task['status'] as String;
    return ListTile(
      leading: CircleAvatar(
        backgroundColor: _statusColor(status),
        child: Text(status[0].toUpperCase(),
            style: const TextStyle(color: Colors.white)),
      ),
      title: Text(task['action'] as String),
      subtitle: Text(task['task_id'] as String,
          style: const TextStyle(fontSize: 11)),
      trailing: Text(status),
    );
  }
}

class _NewTaskDialog extends StatefulWidget {
  const _NewTaskDialog();

  @override
  State<_NewTaskDialog> createState() => _NewTaskDialogState();
}

class _NewTaskDialogState extends State<_NewTaskDialog> {
  final _actionCtrl = TextEditingController();
  final _paramsCtrl = TextEditingController(text: '{}');

  @override
  void dispose() {
    _actionCtrl.dispose();
    _paramsCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('New Task'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          TextField(
            controller: _actionCtrl,
            decoration: const InputDecoration(
                labelText: 'Action (e.g. freecad_box, shell)'),
          ),
          TextField(
            controller: _paramsCtrl,
            decoration: const InputDecoration(labelText: 'Params (JSON)'),
            maxLines: 3,
          ),
        ],
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
        FilledButton(
          onPressed: () {
            try {
              final params =
                  Map<String, dynamic>.from(jsonDecode(_paramsCtrl.text) as Map);
              Navigator.pop(context,
                  {'action': _actionCtrl.text.trim(), 'params': params});
            } catch (_) {
              ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Invalid JSON params')));
            }
          },
          child: const Text('Send'),
        ),
      ],
    );
  }
}
