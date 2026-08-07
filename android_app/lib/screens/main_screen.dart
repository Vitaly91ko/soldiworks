import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/api_service.dart';
import '../services/ws_service.dart';
import 'chat_screen.dart';
import 'monitor_screen.dart';
import 'tasks_screen.dart';
import 'login_screen.dart';

class MainScreen extends StatefulWidget {
  const MainScreen({super.key});

  @override
  State<MainScreen> createState() => _MainScreenState();
}

class _MainScreenState extends State<MainScreen> {
  int _tab = 0;

  final _tabs = const [
    NavigationDestination(icon: Icon(Icons.chat), label: 'Chat'),
    NavigationDestination(icon: Icon(Icons.monitor), label: 'Monitor'),
    NavigationDestination(icon: Icon(Icons.task_alt), label: 'Tasks'),
  ];

  final _screens = const [ChatScreen(), MonitorScreen(), TasksScreen()];

  @override
  void initState() {
    super.initState();
    // Connect WebSocket when main screen loads
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final api = context.read<ApiService>();
      final ws = context.read<WsService>();
      final wsUrl = api.baseUrl.replaceFirst('http', 'ws');
      ws.connect(wsUrl);
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('SoldiWorks AI'),
        actions: [
          IconButton(
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await context.read<ApiService>().logout();
              if (mounted) {
                Navigator.pushReplacement(
                  context,
                  MaterialPageRoute(builder: (_) => const LoginScreen()),
                );
              }
            },
          ),
        ],
      ),
      body: _screens[_tab],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: _tabs,
      ),
    );
  }
}
