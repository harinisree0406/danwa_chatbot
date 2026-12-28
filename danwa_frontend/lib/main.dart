import 'package:flutter/material.dart';

import 'chat_screen.dart';

const green = Color(0xFF1F5C46);
const mint = Color(0xFFEAF4EF);

void main() => runApp(
  MaterialApp(
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: green, primary: green),
      scaffoldBackgroundColor: const Color(0xFFF8FBF9),
    ),
    home: const ChatScreen(),
  ),
);
