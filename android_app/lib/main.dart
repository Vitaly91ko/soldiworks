import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'services/api_service.dart';
import 'services/ws_service.dart';
import 'screens/login_screen.dart';
import 'screens/main_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  final token = prefs.getString('token') ?? '';
  runApp(SoldiWorksApp(initialToken: token));
}

class SoldiWorksApp extends StatelessWidget {
  final String initialToken;
  const SoldiWorksApp({super.key, required this.initialToken});

  @override
  Widget build(BuildContext context) {
    return MultiProvider(
      providers: [
        ChangeNotifierProvider(create: (_) => ApiService(initialToken)),
        ChangeNotifierProvider(create: (ctx) => WsService(
          apiService: ctx.read<ApiService>(),
        )),
      ],
      child: MaterialApp(
        title: 'SoldiWorks AI',
        debugShowCheckedModeBanner: false,
        theme: ThemeData(
          colorScheme: ColorScheme.fromSeed(seedColor: Colors.indigo),
          useMaterial3: true,
        ),
        home: initialToken.isEmpty
            ? const LoginScreen()
            : const MainScreen(),
      ),
    );
  }
}
