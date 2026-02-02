import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:personal_trainer_app/features/shared/config/api_config.dart';

class SurveyPage extends StatefulWidget {
  const SurveyPage({super.key});

  @override
  State<SurveyPage> createState() => _SurveyPageState();
}

class _SurveyPageState extends State<SurveyPage> {
  int _daysPerWeek = 3;
  bool? _includeCardio;
  int _currentStep = 0;
  bool _submitting = false;
  String? _error;
  String? _confirmMsg;

  void _nextStep() => setState(() => _currentStep++);
  void _previousStep() => setState(() => _currentStep--);

  Future<void> _submitSurvey() async {
    setState(() {
      _submitting = true;
      _error = null;
    });

    try {
      final resFuture = http
          .post(
            Uri.parse('$kBaseUrl/survey'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode({
              'days_per_week': _daysPerWeek,
              'include_cardio': _includeCardio,
            }),
          )
          .timeout(const Duration(seconds: 10));

      const minSpinner = Duration(milliseconds: 800);

      final res = await resFuture;
      await Future.delayed(minSpinner);

      if (res.statusCode >= 200 && res.statusCode < 300) {
        final data = jsonDecode(res.body) as Map<String, dynamic>;
        final ok = (data['ok'] == true) || (data['Survey successfully received'] == true);
        final days = data['days'];
        final cardio = data['include_cardio'];
        final msg = ok
            ? 'Survey received. Days: $days • Cardio: ${cardio == true ? 'Yes' : 'No'}.'
            : res.body;

        setState(() {
          _confirmMsg = msg;
          _currentStep++;
        });
      } else {
        setState(() => _error = 'Request failed (${res.statusCode}). Please try again.');
      }
    } catch (_) {
      setState(() => _error = 'Network error. Check that the API is running at $kBaseUrl.');
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_submitting) {
      return const SizedBox.expand(
        child: Center(child: CircularProgressIndicator()),
      );
    }

    Widget content;

    if (_currentStep == 0) {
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
            onChanged: (value) => setState(() => _daysPerWeek = value.round()),
          ),
          const SizedBox(height: 30),
          ElevatedButton(
            onPressed: _nextStep,
            child: const Text('Next'),
          ),
        ],
      );
    } else if (_currentStep == 1) {
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (_error != null) ...[
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              margin: const EdgeInsets.only(bottom: 12),
              decoration: BoxDecoration(
                color: Colors.red.withOpacity(0.10),
                border: Border.all(color: Colors.red),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Text(
                _error!,
                style: const TextStyle(color: Colors.red, fontWeight: FontWeight.w600),
              ),
            ),
          ],
          const Text(
            'Do you want cardio included in your plan?',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 20),
          Wrap(
            spacing: 12,
            children: [
              ChoiceChip(
                label: const Text('Yes'),
                selected: _includeCardio == true,
                onSelected: (_) => setState(() => _includeCardio = true),
              ),
              ChoiceChip(
                label: const Text('No'),
                selected: _includeCardio == false,
                onSelected: (_) => setState(() => _includeCardio = false),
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
                onPressed: (_includeCardio == null) ? null : _submitSurvey,
                child: const Text('Submit'),
              ),
            ],
          ),
        ],
      );
    } else {
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.check_circle, color: Colors.green, size: 60),
          const SizedBox(height: 20),
          const Text(
            'Thank you for completing the survey!',
            style: TextStyle(fontSize: 20),
            textAlign: TextAlign.center,
          ),
          if (_confirmMsg != null) ...[
            const SizedBox(height: 12),
            Text(
              _confirmMsg!,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 16),
            ),
          ],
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