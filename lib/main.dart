import 'package:flutter/material.dart';

void main() => runApp(const MyApp());

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Workout App Prototype',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.deepPurple),
        useMaterial3: true,
      ),
      home: const MyHomePage(),
    );
  }
}

class MyHomePage extends StatefulWidget {
  const MyHomePage({super.key});

  @override
  State<MyHomePage> createState() => _MyHomePageState();
}

class _MyHomePageState extends State<MyHomePage> {
  var selectedIndex = 0;

  @override
  Widget build(BuildContext context) {
    Widget page = switch (selectedIndex) {
      0 => const WelcomePage(),
      1 => const WorkoutPage(),
      2 => const SurveyPage(),
      _ => const SizedBox.shrink(),
    };

    return LayoutBuilder(
      builder: (context, constraints) {
        return Scaffold(
          body: Row(
            children: [
              SafeArea(
                child: NavigationRail(
                  extended: constraints.maxWidth >= 600,
                  destinations: const [
                    NavigationRailDestination(
                      icon: Icon(Icons.home),
                      label: Text('Welcome'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.fitness_center),
                      label: Text('Workout'),
                    ),
                    NavigationRailDestination(
                      icon: Icon(Icons.assignment),
                      label: Text('Survey'),
                    ),
                  ],
                  selectedIndex: selectedIndex,
                  onDestinationSelected: (value) {
                    setState(() => selectedIndex = value);
                  },
                ),
              ),
              Expanded(
                child: Container(
                  color: Theme.of(context).colorScheme.primaryContainer,
                  child: page,
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}

/********************************************************
 * WELCOME PAGE
 ********************************************************/

class WelcomePage extends StatelessWidget {
  const WelcomePage({super.key});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const ColorCard(text: 'Welcome'),
          const SizedBox(height: 12),
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              ElevatedButton(
                onPressed: () {
                  // TODO: handle login
                },
                child: const Text('Log In'),
              ),
              const SizedBox(width: 10),
              ElevatedButton(
                onPressed: () {
                  // TODO: handle register
                },
                child: const Text('Register'),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/********************************************************
 * WORKOUT PAGE
 ********************************************************/

class WorkoutPage extends StatelessWidget {
  const WorkoutPage({super.key});

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: ColorCard(text: 'Workout'),
    );
  }
}

/// Reusable colored card that displays a single line of text.
class ColorCard extends StatelessWidget {
  const ColorCard({super.key, required this.text});
  final String text;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final style = theme.textTheme.displayMedium!
        .copyWith(color: theme.colorScheme.onPrimary);

    return Card(
      color: theme.colorScheme.primary,
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Text(text, style: style),
      ),
    );
  }
}

/********************************************************
 * SURVEY PAGE
 ********************************************************/

class SurveyPage extends StatefulWidget {
  const SurveyPage({super.key});

  @override
  State<SurveyPage> createState() => _SurveyPageState();
}

class _SurveyPageState extends State<SurveyPage> {
  int _daysPerWeek = 3;
  bool? _includeCardio;
  int _currentStep = 0;

  void _nextStep() {
    setState(() {
      _currentStep++;
    });
  }

  void _previousStep() {
    setState(() {
      _currentStep--;
    });
  }

  void _submitSurvey() {
    // This happens when the submit button is pressed
    // Sends data to backend, currently just prints to console
    print('Days per week: $_daysPerWeek');
    print('Include cardio: $_includeCardio');
    setState(() {
      _currentStep++;
    });
  }

  @override
  Widget build(BuildContext context) {
    Widget content;

    if (_currentStep == 0) {
      // --- PAGE 1: How many days per week ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            '$_daysPerWeek days per week',
            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
          const Text(
            'How many days a week do you want to work out?',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          Slider(
            value: _daysPerWeek.toDouble(),
            min: 2,
            max: 6,
            divisions: 4,
            onChanged: (value) {
              setState(() {
                _daysPerWeek = value.round();
              });
            },
          ),
          const SizedBox(height: 30),
          ElevatedButton(
            onPressed: _nextStep,
            child: const Text('Next'),
          ),
        ],
      );
    } else if (_currentStep == 1) {
      // --- PAGE 2: Cardio question with ChoiceChips ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Text(
            'Do you want cardio included in your plan?',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),

          // ChoiceChip options
          Wrap(
            spacing: 12,
            children: [
              ChoiceChip(
                label: const Text('Yes'),
                selected: _includeCardio == true,
                onSelected: (selected) {
                  setState(() {
                    _includeCardio = true;
                  });
                },
              ),
              ChoiceChip(
                label: const Text('No'),
                selected: _includeCardio == false,
                onSelected: (selected) {
                  setState(() {
                    _includeCardio = false;
                  });
                },
              ),
            ],
          ),

          const SizedBox(height: 30),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              ElevatedButton(
                onPressed: _previousStep,
                child: const Text('Back'),
              ),
              const SizedBox(width: 10),
              ElevatedButton(
                onPressed: _includeCardio == null ? null : _submitSurvey,
                child: const Text('Submit'),
              ),
            ],
          ),
        ],
      );
    } else {
      // --- PAGE 3: Confirmation ---
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: const [
          Icon(Icons.check_circle, color: Colors.green, size: 60),
          SizedBox(height: 20),
          Text(
            'Thank you for completing the survey!',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
        ],
      );
    }

    return Center(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 400),
          transitionBuilder: (child, animation) =>
              FadeTransition(opacity: animation, child: child),
          child: content,
        ),
      ),
    );
  }
}
